"""
Official CHDK catalog manager (Stable + Trunk + Beta + Alpha), multi-source downloader,
and integrity verifier. Covers 100% of Canon cameras published on mighty-hoernsche.de.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from typing import Dict, List, Optional, Tuple

from .model_db import PLATFORM_REGIONAL_NAMES

OFFICIAL_STABLE_BASE = "https://mighty-hoernsche.de/"
OFFICIAL_TRUNK_BASE = "https://mighty-hoernsche.de/trunk/"
CATALOG_TTL_SECONDS = 24 * 3600


def classify_series(platform: str, display_name: str) -> str:
    """Classify Canon platform into clean series bucket for browser filtering."""
    p = (platform or "").lower()
    d = (display_name or "").lower()
    if p.startswith("sx") or "powershot sx" in d:
        return "sx"
    if p.startswith(("ixus", "sd", "elph")) or "ixus" in d or "elph" in d or "sd" in p:
        return "ixus"
    if re.match(r"^(g\d|s\d)", p) or "powershot g" in d or re.search(r"powershot s\d", d):
        return "gs"
    if re.match(r"^a\d", p) or "powershot a" in d:
        return "a"
    if p.startswith("m") or "eos m" in d or "powershot m" in d:
        return "m"
    return "other"


class ChdkCatalog:
    def __init__(self, base_dir: str, mirror_base_url: Optional[str] = None) -> None:
        self.base_dir = base_dir
        self.snapshot_path = os.path.join(base_dir, "backend", "catalog_snapshot.json")
        if getattr(sys, "frozen", False):
            self.cache_dir = os.path.join(os.path.expanduser("~"), ".filmos_studio", "cache")
        else:
            self.cache_dir = os.path.join(base_dir, "cache")
        self.zips_dir = os.path.join(self.cache_dir, "zips")
        self.live_cache_path = os.path.join(self.cache_dir, "chdk_catalog_live.json")
        self.mirror_base_url = mirror_base_url.rstrip("/") + "/" if mirror_base_url else None
        os.makedirs(self.zips_dir, exist_ok=True)
        self._data: dict = self._load_initial()

    def _load_initial(self) -> dict:
        # Pick whichever file has more platforms (ensuring upgraded snapshot wins over stale cache)
        best: Optional[dict] = None
        best_count = -1
        for path in (self.snapshot_path, self.live_cache_path):
            if os.path.isfile(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    cnt = len(data.get("platforms", {}))
                    if cnt > best_count:
                        best = data
                        best_count = cnt
                except Exception:
                    pass
        return best or {"source": OFFICIAL_STABLE_BASE, "platforms": {}}

    @property
    def platforms(self) -> Dict[str, dict]:
        return self._data.get("platforms", {})

    def summary(self) -> dict:
        plats = self.platforms
        model_names = sum(max(1, len(v.get("aliases", []))) for v in plats.values())
        return {
            "platform_count": len(plats),
            "named_model_count": model_names,
            "build_count": sum(len(v.get("builds", {})) for v in plats.values()),
            "source": self._data.get("source", OFFICIAL_STABLE_BASE),
            "mirror_enabled": bool(self.mirror_base_url),
        }

    def list_platforms_compact(self, query: str = "", series: str = "all") -> List[dict]:
        """Return COMPLETE searchable & series-filtered list of ALL supported Canon models (zero truncation)."""
        q = (query or "").strip().lower()
        ser = (series or "all").strip().lower()
        out = []
        for slug, info in sorted(
            self.platforms.items(),
            key=lambda kv: kv[1].get("display_name", kv[0]).lower(),
        ):
            raw_aliases = list(info.get("aliases", []))
            regions = PLATFORM_REGIONAL_NAMES.get(slug)
            # Prioritize IXUS naming first for Chinese users (e.g., IXUS 132 before US ELPH 115 / JP IXY 90F)
            ixus_first = [a for a in raw_aliases if "ixus" in a.lower()]
            others = [a for a in raw_aliases if "ixus" not in a.lower()]
            aliases = ixus_first + others
            if regions:
                primary_name = f"Digital {regions['cn']}"
                search_hay = f"{slug} {regions['cn']} {regions['us']} {regions['jp']} {' '.join(aliases)}".lower()
                disp = f"{regions['cn']} / {regions['us']} / {regions['jp']}"
            else:
                primary_name = aliases[0] if aliases else info.get("display_name", slug)
                disp = " / ".join(aliases) if aliases else info.get("display_name", slug)
                search_hay = f"{slug} {disp}".lower()
            s_bucket = classify_series(slug, disp)
            if ser != "all" and s_bucket != ser:
                continue
            if q:
                q_compact = re.sub(r"\s+", "", q)
                if q not in search_hay and q_compact not in re.sub(r"\s+", "", search_hay):
                    continue
            builds = info.get("builds", {})
            fws = sorted(builds.keys())
            out.append(
                {
                    "platform": slug,
                    "display_name": disp,
                    "primary_name": primary_name,
                    "aliases": aliases,
                    "regions": regions,
                    "series": s_bucket,
                    "firmwares": [
                        {
                            "fw_short": k,
                            "fw_display": builds[k].get("fw_display", k.upper()),
                            "chdk_ver": builds[k].get("chdk_ver", ""),
                            "stability": builds[k].get("stability", "STABLE"),
                            "size_kb": builds[k].get("size_kb", 0),
                        }
                        for k in fws
                    ],
                }
            )
        return out

    def refresh_online(self, force: bool = False) -> Tuple[bool, str]:
        """Refresh complete CHDK catalog from BOTH official Stable and Trunk servers."""
        if not force and os.path.isfile(self.live_cache_path):
            age = time.time() - os.path.getmtime(self.live_cache_path)
            if age < CATALOG_TTL_SECONDS:
                return (True, "已使用本地最新官方全量索引缓存。")

        try:
            parsed: Dict[str, dict] = {}
            for channel, base_url in (
                ("stable", OFFICIAL_STABLE_BASE),
                ("trunk", OFFICIAL_TRUNK_BASE),
            ):
                req = urllib.request.Request(base_url, headers={"User-Agent": "FilmOS-Studio/1.1"})
                html = urllib.request.urlopen(req, timeout=22).read().decode("utf-8", errors="ignore")
                rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S | re.I)
                current_name: Optional[str] = None

                for row in rows:
                    tds = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S | re.I)
                    m_full = re.search(
                        r'href="(bins/([a-z0-9_]+)-([a-z0-9]+)-([0-9.]+)-([0-9]+)-full(?:_(ALPHA|BETA))?\.zip)"',
                        row,
                        re.I,
                    )
                    if not m_full:
                        continue
                    rel_url, platform, fw_short, chdk_ver, rev, stability = m_full.groups()
                    platform = platform.lower()
                    fw_short = fw_short.lower()
                    stab = (stability or ("TRUNK" if channel == "trunk" else "STABLE")).upper()

                    if len(tds) >= 4:
                        raw_name = re.sub(r"<[^>]+>", " ", tds[0]).replace("&nbsp;", " ")
                        current_name = re.sub(r"\s+", " ", raw_name).strip()
                        fw_disp = re.sub(r"<[^>]+>", "", tds[1]).strip()
                    elif len(tds) >= 3:
                        fw_disp = re.sub(r"<[^>]+>", "", tds[0]).strip()
                    else:
                        fw_disp = fw_short.upper()

                    size_m = re.search(
                        r'-full(?:_(?:ALPHA|BETA))?\.zip</a>[^<]*<span class="kb">\((\d+)KB\)',
                        row,
                        re.I,
                    )
                    size_kb = int(size_m.group(1)) if size_m else 0

                    entry = parsed.setdefault(
                        platform,
                        {
                            "platform": platform,
                            "display_name": current_name or platform.upper(),
                            "aliases": [],
                            "builds": {},
                        },
                    )
                    if current_name and current_name not in entry["aliases"]:
                        entry["aliases"].append(current_name)
                    if fw_short not in entry["builds"]:
                        entry["builds"][fw_short] = {
                            "fw_short": fw_short,
                            "fw_display": fw_disp,
                            "chdk_ver": chdk_ver,
                            "rev": rev,
                            "stability": stab,
                            "base_url": base_url,
                            "rel_url": rel_url,
                            "filename": os.path.basename(rel_url),
                            "size_kb": size_kb,
                        }

            if len(parsed) < 100:
                return (False, "官方索引解析异常，已保留内置全量稳定索引。")

            self._data = {
                "source": f"{OFFICIAL_STABLE_BASE} (+trunk)",
                "updated_at": int(time.time()),
                "platforms": parsed,
            }
            with open(self.live_cache_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
            total_b = sum(len(v["builds"]) for v in parsed.values())
            return (True, f"已同步官方全量索引：{len(parsed)} 款硬件平台 / {total_b} 个固件版本。")
        except Exception as exc:
            return (False, f"在线同步失败（已使用内置全量离线索引）：{exc}")

    def find_build(self, platform: str, fw_short: str) -> Tuple[Optional[dict], List[str]]:
        p = self.platforms.get((platform or "").lower())
        if not p:
            return (None, [])
        builds = p.get("builds", {})
        available = sorted(builds.keys())
        fw_key = (fw_short or "").lower()
        if fw_key in builds:
            return (builds[fw_key], available)
        if len(available) == 1 and fw_key and available[0].startswith(fw_key):
            return (builds[available[0]], available)
        return (None, available)

    def download_and_verify_build(self, build: dict) -> Tuple[bool, str, dict]:
        filename = build["filename"]
        rel_url = build["rel_url"]
        official_base = build.get("base_url") or OFFICIAL_STABLE_BASE
        dest_path = os.path.join(self.zips_dir, filename)
        tmp_path = dest_path + ".downloading"

        if os.path.isfile(dest_path) and os.path.getsize(dest_path) > 10000:
            ok, info = self._verify_zip_file(dest_path)
            if ok:
                info["from_cache"] = True
                return (True, dest_path, info)

        urls = []
        if self.mirror_base_url:
            urls.append(self.mirror_base_url + rel_url)
        urls.append(official_base + rel_url)

        last_err = ""
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "FilmOS-Studio/1.1"})
                with urllib.request.urlopen(req, timeout=45) as resp:
                    data = resp.read()
                if len(data) < 50000:
                    raise ValueError(f"下载文件体积异常 ({len(data)} bytes)")
                with open(tmp_path, "wb") as f:
                    f.write(data)
                ok, info = self._verify_zip_file(tmp_path)
                if not ok:
                    os.remove(tmp_path)
                    raise ValueError(info.get("error", "ZIP 完整性校验失败"))
                os.replace(tmp_path, dest_path)
                info["from_cache"] = False
                info["download_url"] = url
                return (True, dest_path, info)
            except Exception as exc:
                last_err = str(exc)
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass

        return (False, f"下载官方 CHDK 安装包失败：{last_err}", {})

    @staticmethod
    def _verify_zip_file(path: str) -> Tuple[bool, dict]:
        try:
            with open(path, "rb") as rf:
                sha256 = hashlib.sha256(rf.read()).hexdigest()
            with zipfile.ZipFile(path, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    return (False, {"error": f"压缩包内文件损坏：{bad}"})
                names = zf.namelist()
                names_upper = {n.upper(): n for n in names}
                has_ps_fi2 = "PS.FI2" in names_upper
                has_diskboot = "DISKBOOT.BIN" in names_upper
                camnotes = ""
                if "CAMNOTES.TXT" in names_upper:
                    camnotes = zf.read(names_upper["CAMNOTES.TXT"]).decode("utf-8", errors="ignore")
                return (
                    True,
                    {
                        "sha256": sha256,
                        "size_bytes": os.path.getsize(path),
                        "entry_count": len(names),
                        "has_ps_fi2": has_ps_fi2,
                        "has_diskboot": has_diskboot,
                        "camnotes": camnotes,
                    },
                )
        except Exception as exc:
            return (False, {"error": f"无法打开 ZIP 文件：{exc}"})
