/* ==========================================================================
   TRED v2.0 — 1:1 Pixel Camera Preview, Hot-Swap Config & Modular Games
   ========================================================================== */

const state = {
  drives: [],
  selectedDrive: null,
  presets: [],
  themes: [],
  luaGames: [],
  builtinGames: [],
  selectedGameIds: new Set(["game_doom", "game_plumber", "game_2048", "game_snake"]),
  allModels: [],
  activeSeries: "all",
  searchQuery: "",

  targetPlatform: null,
  targetDisplayName: null,
  targetFwShort: null,
  targetFwDisplay: null,

  activeThemeId: "tred_cinema",
  activeFilmIdx: 0,
  previewWide: true,
  previewLang: "zh",
  wbTint: 1,
  brandTitle: "TRED",
  isBusy: false,
  renderSeq: 0,
};

const $ = (id) => document.getElementById(id);

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(msg, ms = 3200) {
  const el = $("toastBox");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), ms);
}

function getCurrentDrive() {
  return state.drives.find((d) => d.drive === state.selectedDrive) || null;
}

/* ==========================================================================
   Navigation
   ========================================================================== */
function switchTab(tab) {
  const map = {
    workbench: ["tabWorkbench", "viewWorkbench"],
    darkroom: ["tabDarkroom", "viewDarkroom"],
    doubleexp: ["tabDoubleExp", "viewDoubleExp"],
    chdkpro: ["tabChdkPro", "viewChdkPro"],
    games: ["tabGames", "viewGames"],
    sounds: ["tabSounds", "viewSounds"],
    catalog: ["tabCatalog", "viewCatalog"],
    eggs: ["tabEggs", "viewEggs"],
    support: ["tabSupport", "viewSupport"],
  };
  Object.entries(map).forEach(([k, [btnId, viewId]]) => {
    const active = k === tab;
    if ($(btnId)) $(btnId).classList.toggle("active", active);
    if ($(viewId)) $(viewId).classList.toggle("active", active);
  });
  if (tab !== "sounds") {
    stopMyCamAudio();
  }
  if (tab === "darkroom") {
    ensureDarkroomReady();
  } else if (tab === "doubleexp") {
    ensureDoubleExpReady();
  } else if (tab === "chdkpro") {
    refreshChdkProView();
  } else if (tab === "games") {
    refreshGamesView();
  } else if (tab === "sounds") {
    ensureMyCamReady();
  } else if (tab === "eggs") {
    refreshEggsView();
  } else if (tab === "support") {
    ensureSupportReady();
  } else if (tab === "catalog" && state.allModels.length === 0) {
    loadCatalogModels();
  }
}

/* ==========================================================================
   1:1 Real Pixel Camera LCD Preview (rendered directly by backend)
   ========================================================================== */
async function updateRealCameraPreview(slideDir = 0) {
  const f = state.presets[state.activeFilmIdx];
  const theme = state.themes.find((t) => t.id === state.activeThemeId) || state.themes[0];
  if (!f || !theme) return;

  $("activeThemeTitle").textContent = theme.cn_name;
  $("activeThemeDesc").textContent = theme.desc;
  $("chassisBrand").textContent = (state.brandTitle || "TRED 35MM").toUpperCase();
  const resText = state.previewWide
    ? "480 × 240 (16:9 宽屏) · 1:1 实机像素"
    : "360 × 240 (4:3 标屏) · 1:1 实机像素";
  $("screenResLabel").textContent = resText;
  if ($("camScreenSpecTag")) {
    $("camScreenSpecTag").textContent = state.previewWide ? "屏幕：480×240 (16:9)" : "屏幕：360×240 (4:3)";
  }
  if ($("inspThemeDot")) {
    $("inspThemeDot").style.background = theme.preview_accent || "#E5A932";
    $("inspThemeDot").style.boxShadow = `0 0 0 2px ${theme.preview_bg || "#1B1B19"}`;
  }
  if ($("inspThemeCurName")) $("inspThemeCurName").textContent = theme.cn_name;
  if ($("inspThemeCurDesc")) $("inspThemeCurDesc").textContent = theme.desc;

  $("recipeCode").textContent = f.code;
  $("recipeName").textContent = f.cn_name;
  $("recipeEn").textContent = `${f.name} · ISO ${f.iso}`;
  $("recipeEngine").textContent = `${f.base} · EV ${f.ev}`;
  $("recipeDesc").textContent = f.tag;

  document.querySelectorAll(".roll-slot").forEach((el, idx) => {
    el.classList.toggle("active", idx === state.activeFilmIdx);
  });

  const seq = ++state.renderSeq;
  try {
    const res = await window.pywebview.api.render_camera_preview(
      state.activeThemeId,
      state.activeFilmIdx,
      state.wbTint,
      state.previewLang === "zh",
      state.brandTitle || "TRED 35MM",
      state.previewWide
    );
    if (seq !== state.renderSeq || !res || !res.ok) return;
    const img = $("realLcdImg");
    img.src = res.data_uri;
    img.classList.toggle("aspect-43", !state.previewWide);
    if (slideDir !== 0) {
      img.classList.remove("slide-l", "slide-r");
      void img.offsetWidth;
      img.classList.add(slideDir > 0 ? "slide-l" : "slide-r");
    }
  } catch (e) {
    console.error("Preview render error:", e);
  }
}

function renderThemeGrid() {
  const el = $("themeGrid");
  if ($("inspThemeCountPill")) {
    $("inspThemeCountPill").textContent = `${state.themes.length} 款主题`;
  }
  el.innerHTML = state.themes
    .map(
      (t) => `
    <button class="theme-tile ${t.id === state.activeThemeId ? "active" : ""}" data-theme="${t.id}" title="${escapeHtml(t.desc)}">
      <span class="theme-chip" style="background:${t.preview_bg};">
        <span class="theme-chip-line" style="background:${t.preview_accent};"></span>
        <i style="background:${t.preview_accent};"></i>
      </span>
      <span class="theme-tile-body">
        <span class="theme-tile-name">${escapeHtml(t.cn_name)}</span>
        <span class="theme-tile-tag">${escapeHtml(t.tag)}</span>
      </span>
      <span class="theme-tile-ind"></span>
    </button>
  `
    )
    .join("");

  el.querySelectorAll(".theme-tile").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeThemeId = btn.dataset.theme;
      renderThemeGrid();
      updateRealCameraPreview();
      updateActionButtons();
    });
  });
}

function renderFilmStrip() {
  const el = $("filmStripPills");
  el.innerHTML = state.presets
    .map(
      (p, i) => `
    <button class="roll-slot ${i === state.activeFilmIdx ? "active" : ""}" data-idx="${i}" title="${escapeHtml(p.cn_name)} (${p.name})">
      <span class="roll-swatch" style="background:${p.accent};"></span>
      <span class="roll-code">${escapeHtml(p.code)}</span>
    </button>
  `
    )
    .join("");

  el.querySelectorAll(".roll-slot").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeFilmIdx = Number(btn.dataset.idx);
      updateRealCameraPreview();
    });
  });
}

/* ==========================================================================
   SD Card & Separated Firmware / Config Action Controls
   ========================================================================== */
function renderDrives() {
  const sel = $("driveSelect");
  const topPill = $("topSdStatus");
  const tag = $("driveStatusTag");
  const dot = $("sdStatusDot");

  const warnBox = $("driveWarnBox");
  if (!state.drives.length) {
    sel.innerHTML = `<option value="">未检测到可移动 SD 卡</option>`;
    state.selectedDrive = null;
    topPill.textContent = "未插卡";
    topPill.classList.remove("ok", "err");
    tag.textContent = "等待插卡";
    tag.classList.remove("ready");
    if (dot) {
      dot.classList.remove("ok", "warn");
    }
    if (warnBox) {
      warnBox.classList.add("hidden");
      warnBox.innerHTML = "";
    }
  } else {
    sel.innerHTML = state.drives
      .map((d) => {
        const fwTxt = d.has_chdk ? "已装固件" : "未装固件";
        const fsTxt = d.filesystem ? ` · ${d.filesystem}` : "";
        return `<option value="${escapeHtml(d.drive)}">${escapeHtml(d.drive)} ${escapeHtml(d.label || "SD卡")}${escapeHtml(fsTxt)} · ${d.free_gb}GB · ${d.photo_count || 0}张 · ${fwTxt}</option>`;
      })
      .join("");
    if (!state.selectedDrive || !state.drives.some((d) => d.drive === state.selectedDrive)) {
      state.selectedDrive = state.drives[0].drive;
    }
    sel.value = state.selectedDrive;
    const cur = getCurrentDrive();
    const unsafe = cur && (cur.is_safe_target === false || (cur.warnings && cur.warnings.length > 0));
    if (unsafe) {
      topPill.textContent = `${cur.drive} · ${cur.filesystem || "非FAT32"} 警告`;
      topPill.classList.remove("ok");
      topPill.classList.add("err");
      tag.textContent = `不兼容：${cur.filesystem || "非FAT32"}`;
      tag.classList.remove("ready");
      if (dot) {
        dot.classList.remove("ok");
        dot.classList.add("warn");
      }
      if (warnBox) {
        const msgs = (cur.warnings && cur.warnings.length)
          ? cur.warnings.map((w) => `<div>• ${escapeHtml(w)}</div>`).join("")
          : `<div>• 当前存储卡格式为 ${escapeHtml(cur.filesystem || "未知")}，老佳能相机仅识别 FAT32 / FAT16。</div>`;
        warnBox.innerHTML = `<strong>⚠ 存储卡无法直接写卡</strong>${msgs}<div>建议先备份照片，再在相机菜单内格式化（≤32GB）或用 FAT32 工具格式化。</div>`;
        warnBox.classList.remove("hidden");
      }
    } else {
      topPill.textContent = `${cur.drive} · ${cur.has_chdk ? "已装固件" : "空白卡"}`;
      topPill.classList.remove("err");
      topPill.classList.toggle("ok", Boolean(cur.has_chdk));
      tag.textContent = cur.has_chdk
        ? `已装固件 · 可直接换配置`
        : `${cur.filesystem || "FAT32"} · ${cur.photo_count || 0} 张照片`;
      tag.classList.toggle("ready", Boolean(cur.has_chdk));
      if (dot) {
        dot.classList.toggle("ok", Boolean(cur.has_chdk));
        dot.classList.toggle("warn", !cur.has_chdk);
      }
      if (warnBox) {
        warnBox.classList.add("hidden");
        warnBox.innerHTML = "";
      }
    }
  }

  const cur = getCurrentDrive();
  $("btnEject").disabled = !cur;
  $("btnAutoFromCard").disabled = !(cur && cur.latest_jpg);
  updateActionButtons();
}

function setTargetCamera(platform, displayName, fwShort, fwDisplay, reason, screenProfile) {
  state.targetPlatform = platform;
  state.targetDisplayName = displayName;
  state.targetFwShort = fwShort;
  state.targetFwDisplay = fwDisplay || (fwShort ? fwShort.toUpperCase() : "—");

  const box = $("camIdentityBox");
  if (platform && fwShort) {
    box.classList.add("locked");
    $("camDisplayName").textContent = displayName;
    $("camFwChip").textContent = state.targetFwDisplay;
    $("camStatusHint").textContent = reason || "已锁定对应佳能机型与固件";
    if (screenProfile && typeof screenProfile.is_wide === "boolean") {
      state.previewWide = screenProfile.is_wide;
      syncAspectButtons();
      updateRealCameraPreview();
    }
  } else {
    box.classList.remove("locked");
    $("camDisplayName").textContent = "未选择佳能机型";
    $("camFwChip").textContent = "—";
  }
  updateActionButtons();
}

function syncAspectButtons() {
  document.querySelectorAll("#aspectSeg .seg-opt").forEach((b) => {
    b.classList.toggle("active", (b.dataset.wide === "1") === state.previewWide);
  });
}

function updateActionButtons() {
  const cur = getCurrentDrive();
  const hasSd = Boolean(cur);
  const sdSafe = Boolean(cur && cur.is_safe_target !== false);
  const hasChdk = Boolean(cur && cur.has_chdk);
  const hasCam = Boolean(state.targetPlatform && state.targetFwShort);
  const theme = state.themes.find((t) => t.id === state.activeThemeId);
  const themeName = theme ? theme.cn_name : "";
  const langTxt = $("chkChineseUi").checked ? "中文" : "EN";

  const btnMain = $("btnPrimaryDeploy");
  const lbl = $("btnPrimaryLabel");
  const sub = $("btnPrimarySub");

  $("btnClearConfig").disabled = !hasChdk || state.isBusy;
  $("btnUninstall").disabled = !hasSd || state.isBusy;
  $("btnFullReinstall").disabled = !(hasSd && sdSafe && hasCam) || state.isBusy;

  if (state.isBusy) {
    btnMain.disabled = true;
    lbl.textContent = "正在写入并刷写磁盘缓存...";
    sub.textContent = "请勿拔出 SD 卡";
    return;
  }

  if (!hasSd) {
    btnMain.disabled = true;
    lbl.textContent = "安装固件与配置";
    sub.textContent = "请先插入 SD 读卡器并点击刷新";
    return;
  }

  if (!sdSafe) {
    btnMain.disabled = true;
    lbl.textContent = "无法写入：SD 卡非 FAT32 格式";
    sub.textContent = `${cur.drive} (${cur.filesystem || "不兼容"}) · 请先按上方红色提示格式化为 FAT32`;
    return;
  }

  // If CHDK firmware is ALREADY on the SD card, primary action becomes instant hot-swap config!
  if (hasChdk) {
    btnMain.disabled = false;
    lbl.textContent = `仅更新配置（换为「${themeName}」· 不动固件）`;
    sub.textContent = `${cur.drive} 已有 CHDK 固件 · ${langTxt}界面 · 快速写入`;
  } else if (!hasCam) {
    btnMain.disabled = true;
    lbl.textContent = "安装固件与配置";
    sub.textContent = "首次装机请先点击「识机」「原图」或去「机型库」锁定机型";
  } else {
    btnMain.disabled = false;
    lbl.textContent = `安装固件与配置到 ${cur.drive}`;
    sub.textContent = `${state.targetDisplayName} (${state.targetFwDisplay}) · ${themeName} · ${langTxt}`;
  }
}

/* ==========================================================================
   Deploy / Fast Hot-Update / Clear Config / Uninstall
   ========================================================================== */
window.__onDeployProgress = function (payload) {
  const pct = Math.max(0, Math.min(100, Number(payload.pct || 0)));
  $("progressWrap").classList.remove("hidden");
  $("progressFill").style.width = pct + "%";
  $("progressPct").textContent = pct + "%";
  $("progressMsg").textContent = payload.message || "";
};

async function runPrimaryAction() {
  const cur = getCurrentDrive();
  if (!cur || state.isBusy) return;
  if (cur.has_chdk) {
    await runConfigHotUpdate();
  } else {
    await runFullDeploy();
  }
}

async function runConfigHotUpdate() {
  state.isBusy = true;
  updateActionButtons();
  window.__onDeployProgress({ pct: 10, message: "正在热更新界面配置（保留原固件）..." });
  try {
    const res = await window.pywebview.api.update_config(
      state.selectedDrive,
      $("brandInput").value.trim() || "TRED 35MM",
      Number($("wbSelect").value || 0),
      $("chkBootAnim").checked,
      state.activeThemeId,
      $("chkChineseUi").checked,
      $("chkAutoDefault").checked
    );
    state.isBusy = false;
    updateActionButtons();
    if (!res || !res.ok) {
      showToast(res?.error || "更新配置失败");
      return;
    }
    openResultModal(res);
    scanDrives(true);
  } catch (err) {
    state.isBusy = false;
    updateActionButtons();
    showToast("更新失败：" + err);
  }
}

async function runFullDeploy() {
  if (!state.selectedDrive || !state.targetPlatform || !state.targetFwShort) {
    showToast("请先选择 SD 卡与佳能机型固件");
    return;
  }
  state.isBusy = true;
  updateActionButtons();
  window.__onDeployProgress({ pct: 5, message: "正在初始化固件与配置写入..." });
  try {
    const res = await window.pywebview.api.deploy(
      state.selectedDrive,
      state.targetPlatform,
      state.targetFwShort,
      $("brandInput").value.trim() || "TRED 35MM",
      Number($("wbSelect").value || 0),
      $("chkBootAnim").checked,
      state.activeThemeId,
      $("chkChineseUi").checked,
      false, // games managed independently in the 小游戏 tab
      $("chkBackupDcim").checked,
      $("chkAutoDefault").checked
    );
    state.isBusy = false;
    updateActionButtons();
    if (!res || !res.ok) {
      showToast(res?.error || "部署失败");
      return;
    }
    openResultModal(res);
    scanDrives(true);
  } catch (err) {
    state.isBusy = false;
    updateActionButtons();
    showToast("部署异常：" + err);
  }
}

function openResultModal(res) {
  const theme = state.themes.find((t) => t.id === res.theme_id);
  const altKey = res.guide?.alt_cn || "红色录像键 / 打印键";
  const isConfigOnly = res.mode === "config_only";
  $("modalTitle").textContent = isConfigOnly
    ? "配置已热更新（原有固件未改动）"
    : "固件与界面配置已安全写入";

  const audit = res.dcim_audit || {};
  const backup = res.backup_info || {};
  const steps = res.auto_default_script
    ? `
      <li>将相机顶部模式转盘拨至 <code>P</code> 档（绿色 AUTO 档会屏蔽滤镜）。</li>
      <li>回放键开机 → <code>MENU</code> → <code>Firm Update...</code> → <code>OK</code>。</li>
      <li>按 <strong>${escapeHtml(altKey)}</strong> 进入 <code>&lt;ALT&gt;</code>，直接按<strong>快门</strong>即可进入${res.chinese_ui ? "中文" : "英文"}胶片界面。</li>
      <li>按 <code>SET</code> 锁定连续直拍；拍完再按 <code>SET</code> 换卷；按 <code>DISP</code> 切色温；按 <code>MENU</code> 退出。</li>
    `
    : `
      <li>相机拨至 <code>P</code> 档并加载 CHDK 后，进入 <code>&lt;ALT&gt;</code> 选择 <code>FILMSYS.LUA</code> 运行。</li>
    `;

  $("modalBody").innerHTML = `
    <div class="modal-block ok">
      <strong>${escapeHtml(audit.summary || "DCIM 照片零改动")}</strong>
      ${backup.performed ? `<div style="margin-top:3px;">备份路径：<code>${escapeHtml(backup.backup_dir)}</code>（${escapeHtml(backup.reason)}）</div>` : ""}
    </div>
    <div class="modal-block">
      <h4>当前配置</h4>
      <div>主题：<strong>${escapeHtml(theme ? theme.cn_name : res.theme_id)}</strong> · 语言：<strong>${res.chinese_ui ? "简体中文" : "English"}</strong> · 署名：<code>${escapeHtml(res.brand_title)}</code></div>
      <div style="margin-top:4px;color:#9A958C;">后续想换其他界面，直接插卡点「仅更新配置」或「清空配置」，无需再刷固件；想装小游戏请前往顶部「小游戏」模块自由勾选。</div>
    </div>
    <div class="modal-block">
      <h4>上机操作步骤（拔卡前请先点下方安全弹出）</h4>
      <ol>${steps}</ol>
    </div>
  `;
  $("btnModalEject").classList.remove("hidden");
  $("successModal").classList.remove("hidden");
}

/* ==========================================================================
   VIEW 2: STANDALONE MINI-GAMES MODULE
   ========================================================================== */
async function refreshGamesView() {
  try {
    const res = await window.pywebview.api.get_games_catalog(state.selectedDrive || "");
    if (!res || !res.ok) return;
    state.luaGames = res.lua_games || [];
    state.builtinGames = res.builtin_games || [];

    const badge = $("gamesSdBadge");
    if (!res.has_sd) {
      badge.textContent = "未插入 SD 卡";
    } else if (!res.has_chdk) {
      badge.textContent = `${res.drive} · 未安装 CHDK 固件`;
    } else {
      badge.textContent = `${res.drive} · 可自由安装/移除游戏`;
    }

    $("btnInstallSelectedGames").disabled = !(res.has_sd && res.has_chdk);

    $("luaGamesGrid").innerHTML = state.luaGames
      .map((g) => {
        const checked = state.selectedGameIds.has(g.id) || g.installed;
        if (g.installed) state.selectedGameIds.add(g.id);
        return `
          <div class="game-card ${g.installed ? "installed" : ""}">
            <div class="game-card-top">
              <label class="game-check-label">
                <input type="checkbox" class="game-chk" data-gid="${g.id}" ${checked ? "checked" : ""} />
                <span>${escapeHtml(g.name)}</span>
              </label>
              <span class="game-file">${escapeHtml(g.filename)}</span>
            </div>
            <div class="game-desc">${escapeHtml(g.desc)}</div>
            <div class="game-foot">
              <span>${escapeHtml(g.controls)}</span>
              <div>
                ${
                  g.installed
                    ? `<span class="status-on" style="margin-right:8px;">已安装</span>
                       <button class="ctrl-btn btn-rm-game" data-gid="${g.id}">移除</button>`
                    : `<button class="ctrl-btn btn-add-one-game" data-gid="${g.id}" ${res.has_chdk ? "" : "disabled"}>单独写入</button>`
                }
              </div>
            </div>
          </div>`;
      })
      .join("");

    $("luaGamesGrid").querySelectorAll(".game-chk").forEach((chk) => {
      chk.addEventListener("change", () => {
        if (chk.checked) state.selectedGameIds.add(chk.dataset.gid);
        else state.selectedGameIds.delete(chk.dataset.gid);
      });
    });

    $("luaGamesGrid").querySelectorAll(".btn-add-one-game").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const r = await window.pywebview.api.install_games(state.selectedDrive, [btn.dataset.gid]);
        showToast(r?.message || r?.error || "完成");
        refreshGamesView();
      });
    });

    $("luaGamesGrid").querySelectorAll(".btn-rm-game").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const r = await window.pywebview.api.remove_game(state.selectedDrive, btn.dataset.gid);
        state.selectedGameIds.delete(btn.dataset.gid);
        showToast(r?.message || r?.error || "已移除");
        refreshGamesView();
      });
    });

    $("builtinGamesGrid").innerHTML = state.builtinGames
      .map(
        (g) => `
        <div class="builtin-card">
          <strong>${escapeHtml(g.name)}</strong>
          <small>${escapeHtml(g.module)} ${g.installed ? "· 已就绪" : ""}</small>
          <p>${escapeHtml(g.desc)}</p>
        </div>`
      )
      .join("");
  } catch (e) {
    showToast("加载小游戏模块失败：" + e);
  }
}

/* ==========================================================================
   VIEW 3: FULL CANON MODEL CATALOG
   ========================================================================== */
async function loadCatalogModels() {
  const res = await window.pywebview.api.search_models(state.searchQuery, state.activeSeries);
  if (res && res.ok) {
    state.allModels = res.models || [];
    renderCatalogGrid();
  }
}

function renderCatalogGrid() {
  const grid = $("catalogGrid");
  const list = state.allModels;
  $("catalogStats").textContent = `显示 ${list.length} 个平台`;

  if (!list.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;text-align:center;padding:40px;color:#68645D;">没有匹配的佳能机型</div>`;
    return;
  }

  grid.innerHTML = list
    .map((m) => {
      const plat = m.platform;
      const isSelected = plat === state.targetPlatform;
      const aliasArr = m.aliases || [];
      const primary = m.primary_name || m.display_name;
      const reg = m.regions || null;
      const isMultiRegion = Boolean(reg) || aliasArr.length > 1;
      let aliasHtml = "";
      if (reg) {
        aliasHtml = `
          <div class="model-region-tags">
            <span class="reg-pill reg-cn"><b>中版</b>${escapeHtml(reg.cn)}</span>
            <span class="reg-pill reg-us"><b>美版</b>${escapeHtml(reg.us.replace(/^PowerShot\s+/i, ""))}</span>
            <span class="reg-pill reg-jp"><b>日版</b>${escapeHtml(reg.jp)}</span>
          </div>`;
      } else {
        const otherAliases = aliasArr.filter((a) => a !== primary);
        const line = otherAliases.length
          ? `地区同款通用：${otherAliases.join(" / ")}`
          : `全球统一型号：${aliasArr[0] || primary}`;
        aliasHtml = `<div class="model-card-aliases">${escapeHtml(line)}</div>`;
      }
      const regionBadge = isMultiRegion
        ? `<button type="button" class="model-alias-badge" title="中版 IXUS / 美版 ELPH·SD / 日版 IXY 为同一台相机不同地区命名，固件 100% 通用。点击查看说明">同款通用 ?</button>`
        : "";
      const fwBtns = (m.firmwares || [])
        .map((fwObj) => {
          const fwShort = typeof fwObj === "string" ? fwObj : fwObj.fw_short;
          const fwDisp = typeof fwObj === "string" ? fwObj.toUpperCase() : (fwObj.fw_display || fwShort.toUpperCase());
          const active = isSelected && fwShort === state.targetFwShort;
          return `<button class="fw-chip ${active ? "active" : ""}" data-slug="${escapeHtml(plat)}" data-fw="${escapeHtml(fwShort)}">${escapeHtml(fwDisp)}</button>`;
        })
        .join("");
      return `
        <div class="model-card ${isSelected ? "selected" : ""}">
          <div class="model-card-head">
            <span class="model-card-name">${escapeHtml(primary)}</span>
            <span class="model-card-right">${regionBadge}<span class="model-card-slug">${escapeHtml(plat)}</span></span>
          </div>
          ${aliasHtml}
          <div class="fw-chips">${fwBtns}</div>
        </div>`;
    })
    .join("");

  grid.querySelectorAll(".model-alias-badge").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const banner = $("catalogAliasBanner");
      if (banner) {
        banner.classList.remove("hidden");
        banner.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });
  });

  grid.querySelectorAll(".fw-chip").forEach((chip) => {
    chip.addEventListener("click", async () => {
      const res = await window.pywebview.api.select_manual_model(chip.dataset.slug, chip.dataset.fw);
      if (res && res.ok) {
        setTargetCamera(
          res.platform,
          res.display_name,
          chip.dataset.fw,
          res.build ? res.build.fw_display : chip.dataset.fw.toUpperCase(),
          `已选择 ${res.display_name}（屏幕：${res.screen?.gui_res || "自动适配"}）`,
          res.screen
        );
        showToast(`已锁定 ${res.display_name} (${chip.dataset.fw.toUpperCase()})`);
        switchTab("workbench");
      } else {
        showToast(res?.error || "选择失败");
      }
    });
  });
}

/* ==========================================================================
   Events & Bootstrap
   ========================================================================== */
async function scanDrives(silent = false) {
  const res = await window.pywebview.api.scan_drives();
  if (res && res.ok) {
    state.drives = res.drives || [];
    renderDrives();
    if (!silent) {
      showToast(state.drives.length ? `已识别 ${state.drives.length} 张 SD 卡` : "未检测到可移动 SD 卡");
    }
  }
}

async function handleIdentify(res) {
  if (!res || res.cancelled) return;
  if (!res.ok) {
    showToast(res.error || "识机失败，请使用相机直出原图 JPG");
    return;
  }
  const fwObj = res.build || (res.available_firmwares || [])[0];
  setTargetCamera(
    res.platform,
    res.display_name,
    fwObj ? fwObj.fw_short : null,
    fwObj ? fwObj.fw_display : "无精确匹配",
    `原图 EXIF 识别：${res.exif.firmware_display} · 屏幕 ${res.screen?.gui_res || "自动"}`,
    res.screen
  );
  showToast(`已识别 ${res.display_name} (${fwObj ? fwObj.fw_display : ""})`);
}

function bindEvents() {
  // Custom frameless window controls
  $("btnWinMin").addEventListener("click", () => window.pywebview.api.win_minimize());
  $("btnWinMax").addEventListener("click", () => window.pywebview.api.win_toggle_maximize());
  $("btnWinClose").addEventListener("click", () => window.pywebview.api.win_close());

  $("tabWorkbench").addEventListener("click", () => switchTab("workbench"));
  $("tabDarkroom").addEventListener("click", () => switchTab("darkroom"));
  $("tabDoubleExp").addEventListener("click", () => switchTab("doubleexp"));
  $("tabChdkPro").addEventListener("click", () => switchTab("chdkpro"));
  $("tabGames").addEventListener("click", () => switchTab("games"));
  $("tabSounds").addEventListener("click", () => switchTab("sounds"));
  $("tabCatalog").addEventListener("click", () => switchTab("catalog"));
  $("tabSupport").addEventListener("click", () => switchTab("support"));
  if ($("btnTopDonate")) {
    $("btnTopDonate").addEventListener("click", () => {
      switchTab("support");
      switchSupportSubTab("donate");
    });
  }
  $("btnJumpCatalog").addEventListener("click", () => switchTab("catalog"));
  bindDarkroomEvents();
  bindDoubleExpEvents();
  bindChdkProEvents();
  bindMyCamEvents();
  bindEggVaultEvents();
  bindSupportEvents();

  $("driveSelect").addEventListener("change", (e) => {
    state.selectedDrive = e.target.value || null;
    renderDrives();
  });

  $("btnScanDrives").addEventListener("click", () => scanDrives(false));

  $("btnAutoFromCard").addEventListener("click", async () => {
    const cur = getCurrentDrive();
    if (!cur || !cur.latest_jpg) {
      showToast("卡内没有照片，请点「原图」或去「机型库」选择");
      return;
    }
    handleIdentify(await window.pywebview.api.identify_photo(cur.latest_jpg));
  });

  $("btnPickPhoto").addEventListener("click", async () => {
    handleIdentify(await window.pywebview.api.pick_and_identify_photo());
  });

  $("btnPrevFilm").addEventListener("click", () => {
    state.activeFilmIdx = (state.activeFilmIdx - 1 + state.presets.length) % state.presets.length;
    updateRealCameraPreview(-1);
  });

  $("btnNextFilm").addEventListener("click", () => {
    state.activeFilmIdx = (state.activeFilmIdx + 1) % state.presets.length;
    updateRealCameraPreview(1);
  });

  $("btnSimSet").addEventListener("click", () => {
    const f = state.presets[state.activeFilmIdx];
    showToast(`相机内按 SET 后锁定「${f.cn_name}」连续直拍，再按 SET 随时切回换卷`);
  });

  $("btnToggleWb").addEventListener("click", () => {
    state.wbTint = state.wbTint === 0 ? 1 : 0;
    $("wbSelect").value = String(state.wbTint);
    updateRealCameraPreview();
  });

  $("wbSelect").addEventListener("change", (e) => {
    state.wbTint = Number(e.target.value || 0);
    updateRealCameraPreview();
  });

  let brandTimer = null;
  $("brandInput").addEventListener("input", (e) => {
    state.brandTitle = e.target.value.toUpperCase() || "TRED 35MM";
    clearTimeout(brandTimer);
    brandTimer = setTimeout(updateRealCameraPreview, 120);
  });

  // Aspect ratio 16:9 vs 4:3 preview toggle
  document.querySelectorAll("#aspectSeg .seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.previewWide = btn.dataset.wide === "1";
      syncAspectButtons();
      updateRealCameraPreview();
    });
  });

  // Language toggle synced between preview and checkbox
  document.querySelectorAll("#langSeg .seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.previewLang = btn.dataset.lang;
      $("chkChineseUi").checked = state.previewLang === "zh";
      document.querySelectorAll("#langSeg .seg-opt").forEach((b) => b.classList.toggle("active", b === btn));
      updateRealCameraPreview();
      updateActionButtons();
    });
  });

  $("chkChineseUi").addEventListener("change", (e) => {
    state.previewLang = e.target.checked ? "zh" : "en";
    document.querySelectorAll("#langSeg .seg-opt").forEach((b) => {
      b.classList.toggle("active", b.dataset.lang === state.previewLang);
    });
    updateRealCameraPreview();
    updateActionButtons();
  });

  $("btnPrimaryDeploy").addEventListener("click", runPrimaryAction);
  $("btnFullReinstall").addEventListener("click", runFullDeploy);

  $("btnClearConfig").addEventListener("click", async () => {
    if (!state.selectedDrive) return;
    if (!confirm(`仅清空 ${state.selectedDrive} 上的胶片界面配置吗？\n\n已安装的 CHDK 固件、小游戏和 DCIM 照片都会完整保留。`)) {
      return;
    }
    const res = await window.pywebview.api.clear_config(state.selectedDrive);
    showToast(res?.message || res?.error || "已清空配置", 4200);
    scanDrives(true);
  });

  $("btnUninstall").addEventListener("click", async () => {
    if (!state.selectedDrive) return;
    if (!confirm(`确定要从 ${state.selectedDrive} 卸载全部 CHDK 固件与配置吗？\n\nDCIM 照片目录绝对不会被触碰。`)) {
      return;
    }
    const res = await window.pywebview.api.uninstall(state.selectedDrive);
    showToast(res?.message || res?.error || "卸载完成", 4200);
    scanDrives(true);
  });

  const doEject = async () => {
    if (!state.selectedDrive) return;
    const res = await window.pywebview.api.eject(state.selectedDrive);
    showToast(res?.message || "已发送安全弹出指令", 4000);
    $("successModal").classList.add("hidden");
    setTimeout(() => scanDrives(true), 900);
  };

  $("btnEject").addEventListener("click", doEject);
  $("btnModalEject").addEventListener("click", doEject);
  $("btnCloseModal").addEventListener("click", () => $("successModal").classList.add("hidden"));
  $("btnModalClose2").addEventListener("click", () => $("successModal").classList.add("hidden"));

  $("btnToggleAllGames").addEventListener("click", () => {
    const allSelected = state.luaGames.length > 0 && state.luaGames.every((g) => state.selectedGameIds.has(g.id));
    if (allSelected) {
      state.selectedGameIds.clear();
    } else {
      state.luaGames.forEach((g) => state.selectedGameIds.add(g.id));
    }
    $("btnToggleAllGames").textContent = allSelected ? "全选" : "取消全选";
    document.querySelectorAll(".game-chk").forEach((chk) => {
      chk.checked = state.selectedGameIds.has(chk.dataset.gid);
    });
  });

  $("btnInstallSelectedGames").addEventListener("click", async () => {
    const ids = Array.from(state.selectedGameIds);
    if (!ids.length) {
      showToast("请至少勾选 1 款游戏");
      return;
    }
    const res = await window.pywebview.api.install_games(state.selectedDrive, ids);
    showToast(res?.message || res?.error || "操作完成", 4000);
    refreshGamesView();
  });

  $("btnRefreshCatalog").addEventListener("click", async () => {
    showToast("正在同步 CHDK 官方目录...");
    const res = await window.pywebview.api.refresh_catalog();
    showToast(res?.message || "同步完成");
    if (res?.catalog?.named_model_count) {
      $("navModelCount").textContent = res.catalog.named_model_count;
    }
    if (state.allModels.length) loadCatalogModels();
  });

  let searchTimer = null;
  $("catalogSearch").addEventListener("input", (e) => {
    state.searchQuery = e.target.value.trim();
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadCatalogModels, 130);
  });

  $("seriesPills").querySelectorAll(".series-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSeries = btn.dataset.series;
      $("seriesPills").querySelectorAll(".series-btn").forEach((b) => b.classList.toggle("active", b === btn));
      loadCatalogModels();
    });
  });

  if ($("btnCatalogAliasHelp")) {
    $("btnCatalogAliasHelp").addEventListener("click", () => {
      if ($("catalogAliasBanner")) $("catalogAliasBanner").classList.toggle("hidden");
    });
  }
  if ($("btnCloseAliasBanner")) {
    $("btnCloseAliasBanner").addEventListener("click", () => {
      if ($("catalogAliasBanner")) $("catalogAliasBanner").classList.add("hidden");
    });
  }

  const skinSel = $("uiSkinSelect");
  if (skinSel) {
    skinSel.addEventListener("change", (e) => {
      applyUiSkin(e.target.value, true);
    });
  }
}

const VALID_UI_SKINS = ["classic", "studio_light"];
const UI_SKIN_LABELS = {
  classic: "经典原版暗房",
  studio_light: "银白宣纸画室",
};

function applyUiSkin(skinId, announce = false) {
  const skin = VALID_UI_SKINS.includes(skinId) ? skinId : "classic";
  document.body.dataset.uiSkin = skin;
  if ($("uiSkinSelect")) $("uiSkinSelect").value = skin;
  try {
    localStorage.setItem("tred_ui_skin", skin);
  } catch (_) {}
  if (typeof drawMyCamWaveform === "function" && $("mycamWaveCanvas")) {
    drawMyCamWaveform();
  }
  if (announce) {
    showToast(`已切换界面配色：${UI_SKIN_LABELS[skin] || skin}`, 2200);
  }
}

function initUiSkin() {
  let saved = "classic";
  try {
    saved = localStorage.getItem("tred_ui_skin") || "classic";
  } catch (_) {}
  applyUiSkin(saved, false);
}

let _appInitialized = false;

async function initApp() {
  if (_appInitialized) return;
  _appInitialized = true;
  initUiSkin();
  loadDarkroomPersistedPrefs();
  bindEvents();
  try {
    const init = await window.pywebview.api.get_init_state();
    state.presets = init.presets || [];
    state.themes = init.themes || [];
    darkroom.looks = init.darkroom_looks || [];
    darkroom.papers = init.darkroom_papers || [];
    darkroom.finishes = init.darkroom_finishes || [];
    darkroom.frames = init.darkroom_frames || [];
    darkroom.dateStamps = init.darkroom_date_stamps || [];
    dxState.modes = init.double_exp_modes || [];
    dxState.gates = init.double_exp_gates || [];
    chdkPro.features = init.chdk_pro_features || [];
    chdkPro.scripts = init.chdk_pro_scripts || [];
    supportHub.version = init.version || "3.4.0";
    supportHub.qqGroups = init.qq_groups || [];
    supportHub.changelog = init.changelog || [];
    state.luaGames = init.lua_games || [];
    state.builtinGames = init.builtin_games || [];
    eggVault.eggs = init.easter_eggs || [];
    state.drives = init.drives || [];
    $("navModelCount").textContent = init.catalog?.named_model_count || 213;
    if ($("navGameCount")) $("navGameCount").textContent = state.luaGames.length || 26;
    if ($("navEggCount")) $("navEggCount").textContent = eggVault.eggs.length || 10;
    if ($("navDarkroomCount")) $("navDarkroomCount").textContent = darkroom.looks.length || 79;
    if ($("supportVerBadge")) $("supportVerBadge").textContent = `TRED Desktop v${supportHub.version} · 作者 Tred0`;
    if ($("updTitle")) $("updTitle").textContent = `TRED Desktop v${supportHub.version}`;
    if ($("wbSelect")) $("wbSelect").value = String(state.wbTint);

    renderThemeGrid();
    renderFilmStrip();
    renderDrives();
    populateDarkroomMediaSelectors();
    renderDarkroomLooks();
    renderDarkroomPresets();
    syncDarkroomSliderLabels();
    syncDarkroomOutDirLabel();
    await updateRealCameraPreview();
  } catch (err) {
    showToast("初始化失败：" + err);
  }
}

/* ==========================================================================
   VIEW 3: CANON USB MYCAMERA CUSTOM SOUNDS & STARTUP IMAGE (0x900E~0x9011)
   ========================================================================== */
const mycam = {
  initialized: false,
  busy: false,
  camera: null,
  presets: [],
  slots: [],
  totalBytes: 0,
  maxArea: 65504,

  activePresetId: null,
  sourcePath: null,
  sourceName: "",
  sourceDuration: 0,
  peaks: [],
  autoStart: 0,
  autoDuration: 0.7,
  startSec: 0,
  durSec: 0.7,
  speed: 1.0,

  audio: null,
  playingKey: null,
  draggingWave: false,
};

function fmtKB(bytes) {
  return `${(Number(bytes || 0) / 1024).toFixed(1)} KB`;
}

function stopMyCamAudio() {
  if (mycam.audio) {
    try {
      mycam.audio.pause();
      mycam.audio.currentTime = 0;
    } catch (_) {}
    mycam.audio = null;
  }
  mycam.playingKey = null;
  document.querySelectorAll(".slot-play-btn").forEach((b) => {
    b.textContent = "▶ 试听";
  });
  document.querySelectorAll(".preset-play-btn").forEach((b) => {
    b.textContent = "▶";
  });
  const pv = $("btnMyCamPreviewTrim");
  if (pv && !pv.disabled) pv.textContent = "▶ 试听 8-bit 实机音质";
}

function playMyCamAudio(uri, key, btnEl, stopLabel) {
  if (!uri) return;
  if (mycam.playingKey === key) {
    stopMyCamAudio();
    return;
  }
  stopMyCamAudio();
  const a = new Audio(uri);
  mycam.audio = a;
  mycam.playingKey = key;
  if (btnEl && stopLabel) btnEl.textContent = stopLabel;
  a.addEventListener("ended", stopMyCamAudio);
  a.addEventListener("error", () => {
    stopMyCamAudio();
    showToast("音频播放失败");
  });
  a.play().catch(() => stopMyCamAudio());
}

async function ensureMyCamReady() {
  if (mycam.initialized) {
    drawMyCamWaveform();
    return;
  }
  mycam.initialized = true;
  try {
    const init = await window.pywebview.api.mycam_get_init();
    if (init && init.ok) {
      mycam.presets = init.presets || [];
      mycam.slots = init.slots || [];
      if (!init.has_ffmpeg) {
        $("mycamFfmpegNote").textContent = "未检测到 ffmpeg：当前仅支持本地 WAV 文件，安装 ffmpeg 可直接导入 MP4/MP3";
      }
      renderMyCamPresets();
      renderMyCamSlots();
      drawMyCamWaveform();
      // Auto-load the first preset (e.g. 冰冰冰 or 机械快门) into trimmer for immediate audition
      if (mycam.presets.length > 0 && !mycam.sourcePath) {
        loadMyCamMediaPath(mycam.presets[0].path, mycam.presets[0].name, mycam.presets[0].id, true);
      }
    }
  } catch (e) {
    showToast("初始化声音模块失败：" + e);
  }
  mycamProbeUsb(true);
}

async function mycamProbeUsb(silent = false) {
  const btn = $("btnMyCamProbe");
  btn.disabled = true;
  btn.textContent = "扫描中...";
  try {
    const res = await window.pywebview.api.mycam_probe_usb();
    mycam.camera = res;
    if (res && res.slots) {
      mycam.slots = res.slots;
    }
    mycam.maxArea = (res && res.max_area) || 65504;
    mycam.totalBytes = (res && res.total_bytes) || calcMyCamTotalBytes(mycam.slots);
    renderMyCamConnection();
    renderMyCamSlots();
    updateAssignButtonLabels();
    if (!silent) {
      if (res?.connected && res?.supports_custom_sound) {
        showToast(`已连接 ${res.model}（支持自定义槽位 ${res.slot_number}）`);
      } else if (res?.connected) {
        showToast(`${res.model} 固件不支持自定义声音上传`, 4200);
      } else {
        showToast(res?.error || "未检测到佳能 USB 相机", 3600);
      }
    }
  } catch (e) {
    showToast("USB 扫描异常：" + e);
  } finally {
    btn.disabled = false;
    btn.textContent = "扫描 USB 相机";
  }
}

function calcMyCamTotalBytes(slots) {
  const active = (slots || []).filter((s) => (s.active_size || 0) > 0);
  return 42 + 26 * active.length + active.reduce((acc, s) => acc + (s.active_size || 0), 0);
}

function renderMyCamConnection() {
  const c = mycam.camera;
  const dot = $("mycamConnDot");
  const title = $("mycamConnTitle");
  const tag = $("mycamSupportTag");
  const backupBadge = $("mycamBackupBadge");
  const sub = $("mycamConnSub");
  const btnRestore = $("btnMyCamRestore");

  dot.className = "conn-dot";
  tag.className = "sounds-tag";
  backupBadge.classList.add("hidden");
  btnRestore.disabled = true;

  if (!c || !c.connected) {
    title.textContent = "未连接佳能相机";
    tag.textContent = "未连接";
    sub.textContent = "请用 Mini-USB 数据线连接相机并按回放键 [▶] 开机，再点右侧「扫描 USB 相机」（无需装佳能软件）。";
    $("mycamSlotHeading").textContent = "机身自定义槽位 · 槽位 2";
    return;
  }

  title.textContent = c.model || "Canon Camera";
  if (c.supports_custom_sound) {
    dot.classList.add("ok");
    tag.classList.add("tag-ok");
    tag.textContent = `支持槽位 ${c.slot_number || 2}`;
    sub.textContent = `固件 ${c.firmware || "—"} · 槽位总上限 ${fmtKB(c.max_area || 65504)} · 支持 4 项自定义音效与开机画面`;
    $("mycamSlotHeading").textContent = `机身自定义槽位 · 槽位 ${c.slot_number || 2}`;
    if (c.backup_exists) {
      backupBadge.classList.remove("hidden");
      btnRestore.disabled = false;
    }
  } else {
    dot.classList.add("warn");
    tag.classList.add("tag-err");
    tag.textContent = "固件不支持自定义声音";
    sub.textContent = `检测到 ${c.model}（FW ${c.firmware || "—"}），该机型固件未开放 0x900E~0x9011 自定义音效接口。`;
    $("mycamSlotHeading").textContent = `${c.model} · 无可写自定义槽位`;
  }
}

function renderMyCamSlots() {
  const slots = mycam.slots || [];
  const boot = slots.find((s) => s.kind === 0);
  const sounds = slots.filter((s) => s.kind >= 1 && s.kind <= 4);

  // Boot image card (kind=0)
  const bootCard = $("mycamBootCard");
  const bootImg = $("mycamBootImg");
  const bootEmpty = $("mycamBootEmpty");
  const bootState = $("mycamBootState");
  const bootMeta = $("mycamBootMeta");
  const btnClearBoot = $("btnMyCamClearBoot");

  if (boot) {
    bootCard.classList.toggle("staged", !!boot.is_staged);
    if (boot.preview_uri) {
      bootImg.src = boot.preview_uri;
      bootImg.classList.remove("hidden");
      bootEmpty.classList.add("hidden");
    } else {
      bootImg.classList.add("hidden");
      bootEmpty.classList.remove("hidden");
    }
    bootState.className = "slot-badge" + (boot.is_staged ? " staged" : boot.active_size > 0 ? " live" : "");
    bootState.textContent = boot.is_staged ? "待写入" : boot.active_size > 0 ? "机身当前" : "空";
    const sizeText = boot.active_size > 0 ? `${fmtKB(boot.active_size)} / ${fmtKB(boot.max_size)}` : `上限 ${fmtKB(boot.max_size)}`;
    bootMeta.textContent = `${sizeText} · ${boot.source_label || boot.format_label || "JPEG"}`;
    btnClearBoot.classList.toggle("hidden", !boot.is_staged);
  }

  // 4 Sound slot cards
  const stack = $("mycamSoundSlots");
  stack.innerHTML = sounds
    .map((s) => {
      const pct = s.max_size > 0 ? Math.min(100, Math.round((s.active_size / s.max_size) * 100)) : 0;
      const over = s.active_size > s.max_size;
      const fillCls = over ? "over" : s.is_staged ? "staged" : "";
      const badgeCls = s.is_staged ? "staged" : s.active_size > 0 ? "live" : "";
      const badgeText = s.is_staged ? "待写入" : s.active_size > 0 ? "机身当前" : "空";
      const durText = s.active_size > 0 ? `${Number(s.duration || 0).toFixed(2)}s` : "—";
      const szText = `${fmtKB(s.active_size)} / ${fmtKB(s.max_size)}`;
      return `
        <div class="sound-slot-card ${s.is_staged ? "staged" : ""}">
          <div class="slot-row-head">
            <strong>${escapeHtml(s.name)}</strong>
            <span class="slot-badge ${badgeCls}">${badgeText}</span>
          </div>
          <div class="slot-meta-line">
            <span class="slot-meta-source">${escapeHtml(s.source_label || "空")} ${s.active_name ? `(${escapeHtml(s.active_name)})` : ""}</span>
            <span>${durText} · ${szText}</span>
          </div>
          <div class="slot-bottom-row">
            <div class="slot-bar-wrap">
              <div class="meter-track"><div class="meter-fill ${fillCls}" style="width:${pct}%"></div></div>
            </div>
            <div class="slot-btns">
              <button class="ctrl-btn btn-xs slot-play-btn" data-kind="${s.kind}" ${s.preview_uri ? "" : "disabled"}>▶ 试听</button>
              ${s.is_staged ? `<button class="ctrl-btn btn-xs slot-clear-btn" data-kind="${s.kind}">撤销</button>` : ""}
            </div>
          </div>
        </div>`;
    })
    .join("");

  stack.querySelectorAll(".slot-play-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = Number(btn.dataset.kind);
      const slot = mycam.slots.find((x) => x.kind === k);
      if (slot && slot.preview_uri) {
        playMyCamAudio(slot.preview_uri, `slot_${k}`, btn, "■ 停止");
      }
    });
  });

  stack.querySelectorAll(".slot-clear-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const k = Number(btn.dataset.kind);
      const res = await window.pywebview.api.mycam_clear_staged(k);
      if (res && res.ok) {
        mycam.slots = res.slots || [];
        mycam.totalBytes = res.total_bytes || calcMyCamTotalBytes(mycam.slots);
        renderMyCamSlots();
      }
    });
  });

  // Total meter & write button state
  const stagedCount = slots.filter((s) => s.is_staged).length;
  $("mycamStagedCount").textContent = `${stagedCount} 项待写入`;

  const total = calcMyCamTotalBytes(slots);
  mycam.totalBytes = total;
  const maxA = mycam.maxArea || 65504;
  const totalPct = Math.min(100, Math.round((total / maxA) * 100));
  $("mycamTotalMeter").textContent = `${fmtKB(total)} / ${fmtKB(maxA)}`;
  const totalFill = $("mycamTotalFill");
  totalFill.style.width = `${totalPct}%`;
  totalFill.className = "meter-fill" + (total > maxA ? " over" : stagedCount > 0 ? " staged" : "");

  const writeBtn = $("btnMyCamWrite");
  const writeLabel = $("btnMyCamWriteLabel");
  const writeSub = $("btnMyCamWriteSub");
  const conn = mycam.camera;

  if (mycam.busy) {
    writeBtn.disabled = true;
    writeLabel.textContent = "正在写入并回读校验...";
    writeSub.textContent = "请勿断开 USB 数据线";
  } else if (!conn || !conn.connected) {
    writeBtn.disabled = true;
    writeLabel.textContent = "写入相机自定义槽位";
    writeSub.textContent = "请先用 USB 连接佳能相机并点击上方「扫描 USB 相机」";
  } else if (!conn.supports_custom_sound) {
    writeBtn.disabled = true;
    writeLabel.textContent = "当前机型不支持写入";
    writeSub.textContent = `${conn.model} 固件未开放自定义声音接口`;
  } else if (stagedCount === 0) {
    writeBtn.disabled = true;
    writeLabel.textContent = `写入 ${conn.model} 槽位 ${conn.slot_number || 2}`;
    writeSub.textContent = "请先在右侧分配音效，或点上方替换开机画面";
  } else if (total > maxA) {
    writeBtn.disabled = true;
    writeLabel.textContent = "槽位总容量超限";
    writeSub.textContent = `当前 ${fmtKB(total)} 超过上限 ${fmtKB(maxA)}，请缩短部分音效时长`;
  } else {
    writeBtn.disabled = false;
    writeLabel.textContent = `写入 ${conn.model} 槽位 ${conn.slot_number || 2}（${stagedCount} 项修改）`;
    writeSub.textContent = conn.backup_exists
      ? "原厂槽位已备份 · 写入后将立即回读校验"
      : "首次写入前将自动保存原厂槽位备份并回读校验";
  }
}

function updateAssignButtonLabels() {
  const map = { 1: "启动音", 2: "快门音", 3: "操作音", 4: "自拍音" };
  [1, 2, 3, 4].forEach((k) => {
    const btn = $(`btnStageKind${k}`);
    const slot = (mycam.slots || []).find((s) => s.kind === k);
    if (btn && slot) {
      btn.textContent = `设为${map[k]} (≤${Number(slot.max_sec || 0.7).toFixed(2)}s)`;
    }
  });
}

function renderMyCamPresets() {
  const grid = $("mycamPresetsGrid");
  grid.innerHTML = mycam.presets
    .map(
      (p) => `
      <div class="preset-chip ${mycam.activePresetId === p.id ? "active" : ""}" data-pid="${escapeHtml(p.id)}">
        <div class="preset-chip-info">
          <div class="preset-chip-name">${escapeHtml(p.name)}</div>
          <div class="preset-chip-meta">${Number(p.duration || 0).toFixed(2)}s · ${fmtKB(p.size)}</div>
        </div>
        <button class="preset-play-btn" data-pid="${escapeHtml(p.id)}" title="试听预设">▶</button>
      </div>`
    )
    .join("");

  grid.querySelectorAll(".preset-play-btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const p = mycam.presets.find((x) => x.id === btn.dataset.pid);
      if (p && p.audio_uri) {
        playMyCamAudio(p.audio_uri, `preset_${p.id}`, btn, "■");
      }
    });
  });

  grid.querySelectorAll(".preset-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const p = mycam.presets.find((x) => x.id === chip.dataset.pid);
      if (p) {
        loadMyCamMediaPath(p.path, p.name, p.id, false);
      }
    });
  });
}

async function loadMyCamMediaPath(filepath, displayLabel, presetId = null, silent = false) {
  const res = await window.pywebview.api.mycam_analyze_media(filepath);
  applyAnalyzedMedia(res, displayLabel, presetId, silent);
}

function applyAnalyzedMedia(res, displayLabel = "", presetId = null, silent = false) {
  if (!res || res.cancelled) return;
  if (!res.ok) {
    showToast(res.error || "音频解析失败", 4000);
    return;
  }

  mycam.activePresetId = presetId;
  mycam.sourcePath = res.source_path;
  mycam.sourceName = displayLabel || res.filename;
  mycam.sourceDuration = Math.max(0.08, Number(res.duration || 0.7));
  mycam.peaks = res.peaks || [];
  mycam.autoStart = Number(res.auto_start || 0);
  mycam.autoDuration = Math.max(0.12, Number(res.auto_duration || mycam.sourceDuration));

  mycam.startSec = Math.min(mycam.autoStart, Math.max(0, mycam.sourceDuration - 0.1));
  mycam.durSec = Math.min(1.0, Math.max(0.12, Math.min(mycam.autoDuration, mycam.sourceDuration - mycam.startSec)));
  mycam.speed = 1.0;

  $("mycamSourceInfo").textContent = `${mycam.sourceName} · 总长 ${mycam.sourceDuration.toFixed(2)}s`;
  $("mycamWaveTotalLabel").textContent = `${mycam.sourceDuration.toFixed(2)}s`;

  const startRange = $("mycamStartRange");
  startRange.max = String(Math.max(0.05, Number((mycam.sourceDuration - 0.05).toFixed(2))));
  startRange.value = String(mycam.startSec.toFixed(2));
  startRange.disabled = false;

  const durRange = $("mycamDurRange");
  durRange.max = String(Math.min(2.0, Math.max(0.2, Number(mycam.sourceDuration.toFixed(2)))));
  durRange.value = String(mycam.durSec.toFixed(2));
  durRange.disabled = false;

  $("mycamSpeedSelect").value = "1.0";
  $("mycamSpeedSelect").disabled = false;
  $("btnMyCamAutoTrim").disabled = false;
  $("btnMyCamPreviewTrim").disabled = false;
  [1, 2, 3, 4].forEach((k) => {
    $(`btnStageKind${k}`).disabled = false;
  });
  $("btnStageAllSounds").disabled = false;

  renderMyCamPresets();
  syncTrimUi();
  if (!silent) {
    showToast(`已载入「${mycam.sourceName}」(${mycam.sourceDuration.toFixed(2)}s)`);
  }
}

function syncTrimUi() {
  $("mycamStartVal").textContent = `${mycam.startSec.toFixed(2)}s`;
  $("mycamDurVal").textContent = `${mycam.durSec.toFixed(2)}s`;
  const estBytes = Math.round(mycam.durSec * 11025) + 44;
  $("mycamTrimEstimate").textContent = `输出 ${mycam.durSec.toFixed(2)}s · 约 ${fmtKB(estBytes)} · 11025Hz 8-bit`;
  const srcEnd = Math.min(mycam.sourceDuration, mycam.startSec + mycam.durSec * mycam.speed);
  $("mycamWaveSelLabel").textContent = `截取区间：${mycam.startSec.toFixed(2)}s ~ ${srcEnd.toFixed(2)}s（${mycam.speed}x）`;
  drawMyCamWaveform();
}

function drawMyCamWaveform() {
  const canvas = $("mycamWaveCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const W = canvas.width;
  const H = canvas.height;

  const isLight = document.body.dataset.uiSkin === "studio_light";
  ctx.fillStyle = isLight ? "#ECE9E2" : "#0E0E0D";
  ctx.fillRect(0, 0, W, H);

  // Center baseline
  ctx.strokeStyle = isLight ? "#D4CFC4" : "#22221F";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, H / 2);
  ctx.lineTo(W, H / 2);
  ctx.stroke();

  const peaks = mycam.peaks || [];
  if (!peaks.length || mycam.sourceDuration <= 0) {
    ctx.fillStyle = isLight ? "#8A857C" : "#524F49";
    ctx.font = "12px Consolas, monospace";
    ctx.textAlign = "center";
    ctx.fillText("导入音视频文件或点击上方预设后显示波形", W / 2, H / 2 + 4);
    return;
  }

  const dur = mycam.sourceDuration;
  const selStartRatio = Math.max(0, Math.min(1, mycam.startSec / dur));
  const selEndRatio = Math.max(selStartRatio, Math.min(1, (mycam.startSec + mycam.durSec * mycam.speed) / dur));
  const x0 = Math.round(selStartRatio * W);
  const x1 = Math.max(x0 + 3, Math.round(selEndRatio * W));

  // Highlighted selection window
  ctx.fillStyle = isLight ? "rgba(182, 122, 18, 0.16)" : "rgba(229, 169, 50, 0.14)";
  ctx.fillRect(x0, 0, x1 - x0, H);

  const barCount = peaks.length;
  const slotW = W / barCount;
  const barW = Math.max(2, slotW - 3);
  const maxBarH = H - 16;

  for (let i = 0; i < barCount; i++) {
    const ratio = (i + 0.5) / barCount;
    const inSel = ratio >= selStartRatio && ratio <= selEndRatio;
    const amp = Math.max(0.05, (peaks[i] || 0) / 100);
    const bh = Math.max(4, Math.round(amp * maxBarH));
    const bx = Math.round(i * slotW + (slotW - barW) / 2);
    const by = Math.round((H - bh) / 2);
    ctx.fillStyle = inSel ? (isLight ? "#1B1B1D" : "#F1EDE5") : (isLight ? "#BBB5AA" : "#44423C");
    ctx.fillRect(bx, by, barW, bh);
  }

  // Crisp amber selection handles
  ctx.fillStyle = isLight ? "#B67A12" : "#E5A932";
  ctx.fillRect(x0, 0, 2, H);
  ctx.fillRect(Math.min(W - 2, x1 - 2), 0, 2, H);
}

function seekWaveFromEvent(e) {
  if (!mycam.sourcePath || mycam.sourceDuration <= 0) return;
  const canvas = $("mycamWaveCanvas");
  const rect = canvas.getBoundingClientRect();
  const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(1, rect.width)));
  const maxStart = Math.max(0, mycam.sourceDuration - 0.05);
  mycam.startSec = Math.min(maxStart, Number((ratio * mycam.sourceDuration).toFixed(2)));
  $("mycamStartRange").value = String(mycam.startSec.toFixed(2));
  syncTrimUi();
}

async function stageSelectedKinds(kinds) {
  if (!mycam.sourcePath) {
    showToast("请先载入音频素材");
    return;
  }
  const res = await window.pywebview.api.mycam_stage_sound(
    mycam.sourcePath,
    kinds,
    mycam.startSec,
    mycam.durSec,
    mycam.speed,
    mycam.sourceName
  );
  if (!res || !res.ok) {
    showToast(res?.error || "转码分配失败", 4200);
    return;
  }
  mycam.slots = res.slots || [];
  mycam.totalBytes = res.total_bytes || calcMyCamTotalBytes(mycam.slots);
  renderMyCamSlots();
  if (kinds.length === 4) {
    showToast(`已将「${mycam.sourceName}」自动适配并分配到全部 4 个音效槽位`);
  } else {
    const names = { 1: "启动声音", 2: "快门声音", 3: "操作声音", 4: "自拍机声音" };
    showToast(`已分配到「${names[kinds[0]]}」`);
  }
}

function showMyCamResultModal(res) {
  $("modalTitle").textContent = "自定义音效与开屏已写入相机";
  const slotNum = res.slot_number || 2;
  $("modalBody").innerHTML = `
    <div class="modal-block ok">
      <strong>${escapeHtml(res.message || "写入并校验成功")}</strong>
      ${res.backup_path ? `<div style="margin-top:4px;font-size:11px;color:#9A958C;">原厂槽位备份：<code>${escapeHtml(res.backup_path)}</code></div>` : ""}
    </div>
    <div class="modal-block">
      <h4>立刻在相机上开启生效（3 步）</h4>
      <ol>
        <li>直接拔掉 Mini-USB 数据线，按电源键或半按快门退出连接。</li>
        <li>按相机 <code>MENU</code> 键 → 切到 <strong>扳手（设置）</strong> 标签页 → 进入 <code>声音选项</code>。</li>
        <li>把 <code>启动声音</code> / <code>快门声音</code> / <code>操作声音</code> / <code>自拍机声音</code>（及 <code>开机画面</code>）全部切换为 <strong><code>${slotNum}</code></strong>，即刻永久生效！</li>
      </ol>
    </div>
  `;
  $("btnModalEject").classList.add("hidden");
  $("successModal").classList.remove("hidden");
}

function bindMyCamEvents() {
  $("btnMyCamProbe").addEventListener("click", () => mycamProbeUsb(false));

  $("btnMyCamRestore").addEventListener("click", async () => {
    const model = mycam.camera?.model || "当前相机";
    if (!confirm(`确定要将原厂槽位备份无损写回 ${model} 吗？\n\n这会恢复连接前原始的槽位音效与开机画面。`)) {
      return;
    }
    mycam.busy = true;
    renderMyCamSlots();
    try {
      const res = await window.pywebview.api.mycam_restore_factory();
      if (res && res.ok) {
        mycam.slots = res.slots || [];
        showToast(res.message || "已还原原厂备份", 4500);
      } else {
        showToast(res?.error || "还原失败", 4500);
      }
    } finally {
      mycam.busy = false;
      renderMyCamSlots();
    }
  });

  $("btnMyCamPickMedia").addEventListener("click", async () => {
    const res = await window.pywebview.api.mycam_pick_media();
    applyAnalyzedMedia(res, "", null, false);
  });

  $("btnMyCamPickBoot").addEventListener("click", async () => {
    const res = await window.pywebview.api.mycam_pick_boot_image();
    if (!res || res.cancelled) return;
    if (!res.ok) {
      showToast(res.error || "图片处理失败", 4000);
      return;
    }
    mycam.slots = res.slots || [];
    renderMyCamSlots();
    showToast("已编码开机画面并加入待写入队列");
  });

  $("btnMyCamTredBoot").addEventListener("click", async () => {
    const res = await window.pywebview.api.mycam_stage_tred_boot();
    if (!res || !res.ok) {
      showToast(res?.error || "生成 TRED 开屏失败", 4000);
      return;
    }
    mycam.slots = res.slots || [];
    renderMyCamSlots();
    showToast("已生成 TRED 开机画面并加入待写入队列");
  });

  $("btnMyCamClearBoot").addEventListener("click", async () => {
    const res = await window.pywebview.api.mycam_clear_staged(0);
    if (res && res.ok) {
      mycam.slots = res.slots || [];
      renderMyCamSlots();
    }
  });

  $("mycamStartRange").addEventListener("input", (e) => {
    mycam.startSec = Number(e.target.value || 0);
    syncTrimUi();
  });

  $("mycamDurRange").addEventListener("input", (e) => {
    mycam.durSec = Number(e.target.value || 0.7);
    syncTrimUi();
  });

  $("mycamSpeedSelect").addEventListener("change", (e) => {
    mycam.speed = Number(e.target.value || 1.0);
    syncTrimUi();
  });

  $("btnMyCamAutoTrim").addEventListener("click", () => {
    if (!mycam.sourcePath) return;
    mycam.startSec = Math.min(mycam.autoStart, Math.max(0, mycam.sourceDuration - 0.1));
    mycam.durSec = Math.min(2.0, Math.max(0.12, Math.min(mycam.autoDuration, mycam.sourceDuration - mycam.startSec)));
    $("mycamStartRange").value = String(mycam.startSec.toFixed(2));
    $("mycamDurRange").value = String(mycam.durSec.toFixed(2));
    syncTrimUi();
    showToast(`已自动定位有效声音区间（${mycam.startSec.toFixed(2)}s 起）`);
  });

  $("btnMyCamPreviewTrim").addEventListener("click", async () => {
    if (!mycam.sourcePath) return;
    const btn = $("btnMyCamPreviewTrim");
    if (mycam.playingKey === "trim_preview") {
      stopMyCamAudio();
      return;
    }
    btn.disabled = true;
    btn.textContent = "转码试听中...";
    try {
      const res = await window.pywebview.api.mycam_preview_trim(
        mycam.sourcePath,
        mycam.startSec,
        mycam.durSec,
        mycam.speed,
        22178
      );
      btn.disabled = false;
      if (!res || !res.ok) {
        btn.textContent = "▶ 试听 8-bit 实机音质";
        showToast(res?.error || "试听转码失败", 4000);
        return;
      }
      playMyCamAudio(res.audio_uri, "trim_preview", btn, "■ 停止试听");
    } catch (e) {
      btn.disabled = false;
      btn.textContent = "▶ 试听 8-bit 实机音质";
      showToast("试听失败：" + e);
    }
  });

  const waveCanvas = $("mycamWaveCanvas");
  waveCanvas.addEventListener("mousedown", (e) => {
    mycam.draggingWave = true;
    seekWaveFromEvent(e);
  });
  window.addEventListener("mousemove", (e) => {
    if (mycam.draggingWave) seekWaveFromEvent(e);
  });
  window.addEventListener("mouseup", () => {
    mycam.draggingWave = false;
  });

  [1, 2, 3, 4].forEach((k) => {
    $(`btnStageKind${k}`).addEventListener("click", () => stageSelectedKinds([k]));
  });
  $("btnStageAllSounds").addEventListener("click", () => stageSelectedKinds([1, 2, 3, 4]));

  $("btnMyCamWrite").addEventListener("click", async () => {
    if (mycam.busy) return;
    stopMyCamAudio();
    mycam.busy = true;
    renderMyCamSlots();
    try {
      const res = await window.pywebview.api.mycam_write_to_camera();
      if (res && res.ok) {
        mycam.slots = res.slots || [];
        if (mycam.camera && res.backup_path) {
          mycam.camera.backup_exists = true;
          mycam.camera.backup_path = res.backup_path;
        }
        renderMyCamConnection();
        showMyCamResultModal(res);
      } else {
        showToast(res?.error || "写入相机失败", 5000);
      }
    } catch (e) {
      showToast("写入异常：" + e, 5000);
    } finally {
      mycam.busy = false;
      renderMyCamSlots();
    }
  });
}

/* ==========================================================================
   VIEW 2: TRED DESKTOP PRO DARKROOM (SpektraLab 81-wl + MIT LUT + OpenDRT)
   ========================================================================== */
const darkroom = {
  looks: [],
  papers: [],
  finishes: [],
  frames: [],
  dateStamps: [],
  activeGroup: "all",
  searchQuery: "",
  activeLookId: "spk:kodak_portra_400",
  paperId: "kodak_portra_endura",
  finishId: "drt_standard",
  bwGrade: "2",
  filmFormat: "35mm",

  photos: [],
  selectedPaths: new Set(),
  activePhotoIdx: -1,

  kelvin: 5500,
  tint: 0,
  enlargerM: 0,
  enlargerY: 0,
  strength: 100,
  exposureEv: 0.0,
  halationPct: 100,
  diffusionPct: 30,
  bloomPct: 60,
  dreamGlowPct: 0,
  glowPct: 0,
  contrastVal: 0,
  highlightsVal: 0,
  shadowsVal: 0,
  saturationVal: 0,
  clarityVal: 0,
  fadePct: 0,
  grainPct: 100,
  vignettePct: 100,

  frameStyle: "off",
  plateEnabled: true,
  signature: "",
  showStock: true,
  showFocal: true,
  showExposure: true,
  showDate: true,
  dateStampStyle: "off",

  favorites: new Set(),
  customPresets: [],
  customOutDir: "",

  splitMode: true,
  splitPct: 50,
  holdingOrig: false,
  draggingSplit: false,
  inFlight: false,
  pendingMode: null,
  settleTimer: null,
  lastOutDir: "",
  busy: false,
};

function loadDarkroomPersistedPrefs() {
  try {
    const favs = JSON.parse(localStorage.getItem("tred_dr_favorites") || "[]");
    if (Array.isArray(favs)) darkroom.favorites = new Set(favs);
  } catch (_) {}
  try {
    const presets = JSON.parse(localStorage.getItem("tred_dr_presets") || "[]");
    if (Array.isArray(presets)) darkroom.customPresets = presets;
  } catch (_) {}
  try {
    const outDir = localStorage.getItem("tred_dr_export_dir") || "";
    darkroom.customOutDir = outDir;
  } catch (_) {}
  try {
    const prefs = JSON.parse(localStorage.getItem("tred_dr_prefs") || "{}");
    if (prefs && typeof prefs === "object") {
      if (typeof prefs.signature === "string") darkroom.signature = prefs.signature;
      if (typeof prefs.frameStyle === "string") darkroom.frameStyle = prefs.frameStyle;
      if (typeof prefs.plateEnabled === "boolean") darkroom.plateEnabled = prefs.plateEnabled;
      if (typeof prefs.showStock === "boolean") darkroom.showStock = prefs.showStock;
      if (typeof prefs.showFocal === "boolean") darkroom.showFocal = prefs.showFocal;
      if (typeof prefs.showExposure === "boolean") darkroom.showExposure = prefs.showExposure;
      if (typeof prefs.showDate === "boolean") darkroom.showDate = prefs.showDate;
      if (typeof prefs.dateStampStyle === "string") darkroom.dateStampStyle = prefs.dateStampStyle;
    }
  } catch (_) {}
  if ($("inpDrSignature")) $("inpDrSignature").value = darkroom.signature;
  if ($("chkDrPlateEnabled")) $("chkDrPlateEnabled").checked = darkroom.plateEnabled;
  if ($("chkDrShowStock")) $("chkDrShowStock").checked = darkroom.showStock;
  if ($("chkDrShowFocal")) $("chkDrShowFocal").checked = darkroom.showFocal;
  if ($("chkDrShowExposure")) $("chkDrShowExposure").checked = darkroom.showExposure;
  if ($("chkDrShowDate")) $("chkDrShowDate").checked = darkroom.showDate;
}

function saveDarkroomPrefs() {
  try {
    localStorage.setItem(
      "tred_dr_prefs",
      JSON.stringify({
        signature: darkroom.signature,
        frameStyle: darkroom.frameStyle,
        plateEnabled: darkroom.plateEnabled,
        showStock: darkroom.showStock,
        showFocal: darkroom.showFocal,
        showExposure: darkroom.showExposure,
        showDate: darkroom.showDate,
        dateStampStyle: darkroom.dateStampStyle,
      })
    );
  } catch (_) {}
}

function saveDarkroomFavorites() {
  try {
    localStorage.setItem("tred_dr_favorites", JSON.stringify(Array.from(darkroom.favorites)));
  } catch (_) {}
}

function saveDarkroomCustomPresets() {
  try {
    localStorage.setItem("tred_dr_presets", JSON.stringify(darkroom.customPresets));
  } catch (_) {}
}

function syncDarkroomOutDirLabel() {
  const lbl = $("drOutDirLabel");
  const resetBtn = $("btnDrResetOutDir");
  if (!lbl) return;
  if (darkroom.customOutDir) {
    lbl.textContent = `导出目录：${darkroom.customOutDir}`;
    lbl.title = darkroom.customOutDir;
    if (resetBtn) resetBtn.classList.remove("hidden");
  } else {
    lbl.textContent = "导出目录：默认（图片/TRED_Darkroom）";
    lbl.title = "默认保存到 我的图片/TRED_Darkroom（自动保留原图 EXIF）";
    if (resetBtn) resetBtn.classList.add("hidden");
  }
}

function renderDarkroomPresets() {
  const box = $("drPresetList");
  if (!box) return;
  if (!darkroom.customPresets.length) {
    box.innerHTML = '<span class="dr-preset-empty">暂无保存的预设，调好胶卷与柔光参数后可一键保存</span>';
    return;
  }
  box.innerHTML = darkroom.customPresets
    .map(
      (p, idx) => `
      <span class="dr-preset-pill" data-pidx="${idx}" title="点击套用「${escapeHtml(p.name)}」">
        <span>${escapeHtml(p.name)}</span>
        <button class="dr-preset-del" data-del="${idx}" title="删除预设">×</button>
      </span>`
    )
    .join("");
  box.querySelectorAll(".dr-preset-pill").forEach((pill) => {
    pill.addEventListener("click", (e) => {
      if (e.target.classList.contains("dr-preset-del")) return;
      const idx = Number(pill.dataset.pidx);
      const p = darkroom.customPresets[idx];
      if (!p) return;
      applyDarkroomPresetObj(p);
      showToast(`已套用自定义预设「${p.name}」`);
    });
  });
  box.querySelectorAll(".dr-preset-del").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const idx = Number(btn.dataset.del);
      darkroom.customPresets.splice(idx, 1);
      saveDarkroomCustomPresets();
      renderDarkroomPresets();
    });
  });
}

function applyDarkroomPresetObj(p) {
  if (p.activeLookId) darkroom.activeLookId = p.activeLookId;
  if (p.paperId) darkroom.paperId = p.paperId;
  if (p.finishId) darkroom.finishId = p.finishId;
  if (p.bwGrade) darkroom.bwGrade = p.bwGrade;
  if (p.filmFormat) darkroom.filmFormat = p.filmFormat;
  const numMap = [
    ["kelvin", "rngDrKelvin"],
    ["tint", "rngDrTint"],
    ["enlargerM", "rngDrEnlM"],
    ["enlargerY", "rngDrEnlY"],
    ["strength", "rngDrStrength"],
    ["exposureEv", "rngDrEv"],
    ["halationPct", "rngDrHalation"],
    ["diffusionPct", "rngDrDiffusion"],
    ["bloomPct", "rngDrBloom"],
    ["dreamGlowPct", "rngDrDreamGlow"],
    ["glowPct", "rngDrGlow"],
    ["contrastVal", "rngDrContrast"],
    ["highlightsVal", "rngDrHighlights"],
    ["shadowsVal", "rngDrShadows"],
    ["saturationVal", "rngDrSaturation"],
    ["clarityVal", "rngDrClarity"],
    ["fadePct", "rngDrFade"],
    ["grainPct", "rngDrGrain"],
    ["vignettePct", "rngDrVignette"],
  ];
  numMap.forEach(([key, elId]) => {
    if (typeof p[key] === "number") {
      darkroom[key] = p[key];
      if ($(elId)) $(elId).value = String(p[key]);
    }
  });
  if (typeof p.frameStyle === "string") {
    darkroom.frameStyle = p.frameStyle;
    if ($("selDrFrameStyle")) $("selDrFrameStyle").value = p.frameStyle;
  }
  if (typeof p.dateStampStyle === "string") {
    darkroom.dateStampStyle = p.dateStampStyle;
    if ($("selDrDateStamp")) $("selDrDateStamp").value = p.dateStampStyle;
  }
  if (typeof p.signature === "string") {
    darkroom.signature = p.signature;
    if ($("inpDrSignature")) $("inpDrSignature").value = p.signature;
  }
  $("drFormatSeg").querySelectorAll(".seg-opt").forEach((b) => b.classList.toggle("active", b.dataset.fmt === darkroom.filmFormat));
  syncDarkroomFramePanel();
  syncDarkroomSliderLabels();
  renderDarkroomLooks();
  requestDarkroomPreview("hq");
}

window.__onDarkroomProgress = (payload) => {
  if (!payload) return;
  $("drProgWrap").classList.remove("hidden");
  $("drProgFill").style.width = `${payload.pct || 0}%`;
  $("drProgPct").textContent = `${payload.pct || 0}%`;
  $("drProgMsg").textContent = payload.message || "正在冲洗导出...";
};

function syncDarkroomFramePanel() {
  const frameObj = darkroom.frames.find((f) => f.id === darkroom.frameStyle);
  const supportsPlate = Boolean(frameObj && frameObj.supports_plate);
  const box = $("drExifPlateBox");
  const fields = $("drExifPlateFields");
  if (box) box.classList.toggle("hidden", !supportsPlate);
  if (fields) fields.classList.toggle("hidden", !darkroom.plateEnabled);
}

function populateDarkroomMediaSelectors() {
  const paperSel = $("selDrPaper");
  if (paperSel && darkroom.papers.length) {
    const colorPapers = darkroom.papers.filter((p) => p.kind === "color");
    paperSel.innerHTML = colorPapers
      .map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)}</option>`)
      .join("");
    paperSel.value = darkroom.paperId || "kodak_portra_endura";
  }
  const finSel = $("selDrFinish");
  if (finSel && darkroom.finishes.length) {
    finSel.innerHTML = darkroom.finishes
      .map((f) => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.name)}</option>`)
      .join("");
    finSel.value = darkroom.finishId || "drt_standard";
  }
  const frameSel = $("selDrFrameStyle");
  if (frameSel && darkroom.frames.length) {
    const noneItems = darkroom.frames.filter((f) => f.group === "none");
    const plateItems = darkroom.frames.filter((f) => f.group === "white" || f.group === "instant" || f.group === "cinema");
    const rebateItems = darkroom.frames.filter((f) => f.group === "rebate");
    const renderOpts = (arr) =>
      arr.map((f) => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.name)}</option>`).join("");
    frameSel.innerHTML =
      renderOpts(noneItems) +
      `<optgroup label="画廊白框 · 拍立得 · 装裱（支持 EXIF 铭牌）">${renderOpts(plateItems)}</optgroup>` +
      `<optgroup label="胶片齿孔黑边（15 款）">${renderOpts(rebateItems)}</optgroup>`;
    frameSel.value = darkroom.frameStyle || "off";
    if ($("drFrameCountPill")) {
      $("drFrameCountPill").textContent = `${darkroom.frames.length} 款相框`;
    }
    syncDarkroomFramePanel();
  }
  const dsSel = $("selDrDateStamp");
  if (dsSel && darkroom.dateStamps.length) {
    dsSel.innerHTML = darkroom.dateStamps
      .map((d) => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.name)}</option>`)
      .join("");
    dsSel.value = darkroom.dateStampStyle || "off";
  }
}

async function ensureDarkroomReady() {
  if (!darkroom.looks.length || !darkroom.frames.length) {
    try {
      const res = await window.pywebview.api.darkroom_get_looks();
      if (res && res.ok) {
        darkroom.looks = res.looks || [];
        darkroom.papers = res.papers || [];
        darkroom.finishes = res.finishes || [];
        darkroom.frames = res.frames || [];
        darkroom.dateStamps = res.date_stamps || [];
      }
    } catch (_) {}
  }
  populateDarkroomMediaSelectors();
  renderDarkroomLooks();
  updateDarkroomButtons();
  if (darkroom.photos.length === 0 && state.selectedDrive) {
    darkroomScanSd(true);
  }
}

function getActiveDarkroomLook() {
  return darkroom.looks.find((l) => l.id === darkroom.activeLookId) || darkroom.looks[0] || null;
}

function syncDarkroomPaperPanel() {
  const look = getActiveDarkroomLook();
  if (!look) return;
  const panel = $("drPaperPanel");
  const colorBox = $("drColorPaperBox");
  const bwBox = $("drBwGradeBox");
  const finBox = $("drFinishBox");
  const titleEl = $("drPaperPanelTitle");
  const badgeEl = $("drEngineBadge");

  if (look.engine === "spektralab") {
    panel.classList.remove("hidden");
    badgeEl.textContent = "81波长 SpektraLab";
    if (look.isMono) {
      titleEl.textContent = "黑白可变反差相纸（Ilford MG IV）";
      colorBox.classList.add("hidden");
      bwBox.classList.remove("hidden");
      finBox.classList.add("hidden");
    } else if (look.isSlide) {
      titleEl.textContent = "E-6 / K-14 反转正片（D50 灯箱直出）";
      colorBox.classList.add("hidden");
      bwBox.classList.add("hidden");
      finBox.classList.add("hidden");
    } else {
      titleEl.textContent = "暗房印相相纸与放大机滤色";
      colorBox.classList.remove("hidden");
      bwBox.classList.add("hidden");
      finBox.classList.add("hidden");
      if ($("selDrPaper") && darkroom.paperId) {
        $("selDrPaper").value = darkroom.paperId;
      }
    }
  } else if (look.engine === "opendrt") {
    panel.classList.remove("hidden");
    titleEl.textContent = "光学相纸与黑柔质感";
    badgeEl.textContent = "OpenDRT · Filmulator";
    colorBox.classList.add("hidden");
    bwBox.classList.add("hidden");
    finBox.classList.remove("hidden");
  } else {
    panel.classList.remove("hidden");
    titleEl.textContent = look.group === "tred_master" ? "TRED 胶片风格 33³ LUT" : "Spectral Film 33³ LUT";
    badgeEl.textContent = look.group === "tred_master" ? "TRED LUT" : "Spectral LUT";
    colorBox.classList.add("hidden");
    bwBox.classList.add("hidden");
    finBox.classList.add("hidden");
  }
}

function renderDarkroomLooks() {
  const grid = $("drLookGrid");
  if (!grid) return;
  const q = (darkroom.searchQuery || "").toLowerCase();
  const filtered = darkroom.looks.filter((l) => {
    if (darkroom.activeGroup === "fav" && !darkroom.favorites.has(l.id)) return false;
    if (darkroom.activeGroup === "spektralab" && l.engine !== "spektralab") return false;
    if (darkroom.activeGroup === "lut" && l.engine !== "spectral_lut") return false;
    if (darkroom.activeGroup === "opendrt" && l.engine !== "opendrt") return false;
    if (q) {
      const hay = `${l.name || ""} ${l.brand || ""} ${l.shortTag || ""} ${l.subtitle || ""} ${l.id || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if ($("drCatalogTitle")) {
    $("drCatalogTitle").textContent = `胶卷库（${filtered.length} / ${darkroom.looks.length}）`;
  }

  if (!filtered.length && darkroom.activeGroup === "fav") {
    grid.innerHTML = '<div style="grid-column:1/-1;padding:18px 8px;text-align:center;font-size:11px;color:var(--ink-muted);">还没有收藏胶卷，点击任意胶卷右上角 ☆ 即可收藏</div>';
    syncDarkroomPaperPanel();
    updateDarkroomLookBanner();
    return;
  }

  grid.innerHTML = filtered
    .map((l) => {
      const active = l.id === darkroom.activeLookId ? " active" : "";
      const isFav = darkroom.favorites.has(l.id);
      let tagCls = "is-drt";
      let prefix = "DRT·";
      if (l.engine === "spektralab") {
        tagCls = "is-spk";
        prefix = "SPK·";
      } else if (l.group === "tred_master") {
        tagCls = "is-app";
        prefix = "APP·";
      } else if (l.engine === "spectral_lut") {
        tagCls = "is-sfl";
        prefix = "MIT·";
      }
      return `
        <div class="dr-look-card${active}" role="button" tabindex="0" data-lid="${escapeHtml(l.id)}" title="${escapeHtml(l.subtitle || l.name)}">
          <button class="dr-fav-btn${isFav ? " is-fav" : ""}" data-fav="${escapeHtml(l.id)}" title="${isFav ? "取消收藏" : "星标收藏"}">${isFav ? "★" : "☆"}</button>
          <div class="dr-look-card-top">
            <span class="dr-look-dot" style="background:${escapeHtml(l.accentHex || "#D9A45B")}"></span>
            <span class="dr-look-card-tag ${tagCls}">${prefix}${escapeHtml(l.shortTag || l.id)}</span>
          </div>
          <div class="dr-look-card-name">${escapeHtml(l.name)}</div>
        </div>
      `;
    })
    .join("");

  grid.querySelectorAll(".dr-fav-btn").forEach((star) => {
    star.addEventListener("click", (e) => {
      e.stopPropagation();
      const id = star.dataset.fav;
      if (darkroom.favorites.has(id)) darkroom.favorites.delete(id);
      else darkroom.favorites.add(id);
      saveDarkroomFavorites();
      renderDarkroomLooks();
    });
  });

  grid.querySelectorAll(".dr-look-card").forEach((btn) => {
    btn.addEventListener("click", () => {
      darkroom.activeLookId = btn.dataset.lid;
      const picked = getActiveDarkroomLook();
      if (picked && picked.engine === "spektralab" && picked.defaultPaper && !picked.isMono) {
        darkroom.paperId = picked.defaultPaper;
      }
      renderDarkroomLooks();
      syncDarkroomPaperPanel();
      updateDarkroomLookBanner();
      scheduleDarkroomRender(true);
    });
  });
  syncDarkroomPaperPanel();
  updateDarkroomLookBanner();
}

function updateDarkroomLookBanner() {
  const look = getActiveDarkroomLook();
  if (!look) return;
  $("drActiveLookTag").textContent = look.shortTag || look.id.toUpperCase();
  $("drActiveLookName").textContent = look.name;
  $("drActiveLookSub").textContent = look.subtitle || "";
}

function renderDarkroomPhotoList() {
  const list = $("drThumbList");
  $("drPhotoCount").textContent = `${darkroom.photos.length} 张`;
  if (!darkroom.photos.length) {
    list.innerHTML = '<div class="dr-empty-strip">点击上方按钮导入 SD 卡或电脑照片</div>';
    $("drEmptyStage").classList.remove("hidden");
    $("drCompareBox").classList.add("hidden");
    $("drCurPhotoName").textContent = "TRED 暗房冲洗";
    $("drCurPhotoMeta").textContent = "SpektraLab 光谱模型 · Spectral LUT · OpenDRT 调色";
    updateDarkroomButtons();
    return;
  }

  list.innerHTML = darkroom.photos
    .map((p, idx) => {
      const active = idx === darkroom.activePhotoIdx ? " active" : "";
      const checked = darkroom.selectedPaths.has(p.path) ? "checked" : "";
      const rollBadge = p.camera_film_name
        ? `<div class="dr-thumb-roll">机内：${escapeHtml(p.camera_film_name)}</div>`
        : `<div class="dr-thumb-date">${escapeHtml(p.date_str || "")}</div>`;
      return `
        <div class="dr-thumb-item${active}" data-idx="${idx}">
          <input type="checkbox" class="dr-thumb-chk" data-path="${escapeHtml(p.path)}" ${checked} />
          <img class="dr-thumb-img" src="${p.thumb || ""}" alt="" />
          <div class="dr-thumb-meta">
            <div class="dr-thumb-name">${escapeHtml(p.name)}</div>
            ${rollBadge}
          </div>
        </div>
      `;
    })
    .join("");

  list.querySelectorAll(".dr-thumb-item").forEach((el) => {
    el.addEventListener("click", (e) => {
      if (e.target.classList.contains("dr-thumb-chk")) return;
      selectDarkroomPhoto(Number(el.dataset.idx));
    });
  });

  list.querySelectorAll(".dr-thumb-chk").forEach((chk) => {
    chk.addEventListener("change", () => {
      const p = chk.dataset.path;
      if (chk.checked) darkroom.selectedPaths.add(p);
      else darkroom.selectedPaths.delete(p);
      updateDarkroomButtons();
    });
  });

  updateDarkroomButtons();
}

function selectDarkroomPhoto(idx) {
  if (idx < 0 || idx >= darkroom.photos.length) return;
  darkroom.activePhotoIdx = idx;
  const photo = darkroom.photos[idx];
  if (photo.camera_film_id && darkroom.looks.some((l) => l.id === photo.camera_film_id)) {
    darkroom.activeLookId = photo.camera_film_id;
    const lk = getActiveDarkroomLook();
    if (lk && lk.defaultPaper && !lk.isMono) darkroom.paperId = lk.defaultPaper;
    renderDarkroomLooks();
  }
  renderDarkroomPhotoList();
  scheduleDarkroomRender(true);
}

function updateDarkroomButtons() {
  const hasPhotos = darkroom.photos.length > 0;
  const hasActive = darkroom.activePhotoIdx >= 0 && darkroom.activePhotoIdx < darkroom.photos.length;
  const selCount = darkroom.selectedPaths.size;

  $("btnDrSelectAll").disabled = !hasPhotos || darkroom.busy;
  $("btnDrClearList").disabled = !hasPhotos || darkroom.busy;
  $("btnDrExportOne").disabled = !hasActive || darkroom.busy;
  $("btnDrExportBatch").disabled = selCount === 0 || darkroom.busy;
  $("btnDrExportBatch").textContent = `批量冲洗导出 (${selCount})`;

  const allSel = hasPhotos && darkroom.photos.every((p) => darkroom.selectedPaths.has(p.path));
  $("btnDrSelectAll").textContent = allSel ? "取消全选" : "全选";
}

function updateSplitVisuals() {
  const box = $("drCompareBox");
  const clip = $("drOrigClip");
  const line = $("drSplitLine");
  const tagL = $("drTagLeft");
  const tagR = $("drTagRight");

  if (darkroom.holdingOrig) {
    clip.style.clipPath = "inset(0 0% 0 0)";
    line.classList.add("hidden");
    tagL.textContent = "原图对比中";
    tagL.classList.remove("hidden");
    tagR.classList.add("hidden");
    return;
  }

  if (darkroom.splitMode) {
    const rightCut = Math.max(0, Math.min(100, 100 - darkroom.splitPct));
    clip.style.clipPath = `inset(0 ${rightCut}% 0 0)`;
    line.style.left = `${darkroom.splitPct}%`;
    line.classList.remove("hidden");
    box.classList.remove("no-split");
    tagL.textContent = "原图";
    tagL.classList.remove("hidden");
    tagR.classList.remove("hidden");
  } else {
    clip.style.clipPath = "inset(0 100% 0 0)";
    line.classList.add("hidden");
    box.classList.add("no-split");
    tagL.classList.add("hidden");
    tagR.classList.remove("hidden");
  }
}

function buildDarkroomOpts(interactive = false) {
  return {
    paper_id: darkroom.paperId,
    finish_id: darkroom.finishId,
    strength: darkroom.strength / 100.0,
    exposure_ev: darkroom.exposureEv,
    kelvin: darkroom.kelvin,
    tint: darkroom.tint / 100.0,
    enlarger_m: darkroom.enlargerM,
    enlarger_y: darkroom.enlargerY,
    bw_grade: darkroom.bwGrade,
    halation_mult: darkroom.halationPct / 100.0,
    bloom_mult: darkroom.bloomPct / 100.0,
    dream_glow: darkroom.dreamGlowPct / 100.0,
    glow_amount: darkroom.glowPct / 100.0,
    contrast: darkroom.contrastVal / 100.0,
    highlights: darkroom.highlightsVal / 100.0,
    shadows: darkroom.shadowsVal / 100.0,
    saturation: darkroom.saturationVal / 100.0,
    clarity: darkroom.clarityVal / 100.0,
    fade: darkroom.fadePct / 100.0,
    diffusion_amount: darkroom.diffusionPct / 100.0,
    grain_mult: darkroom.grainPct / 100.0,
    vignette_mult: darkroom.vignettePct / 100.0,
    clarity_mult: 1.0,
    film_format: darkroom.filmFormat,
    frame_style: darkroom.frameStyle,
    plate_enabled: darkroom.plateEnabled,
    signature: darkroom.signature,
    show_stock: darkroom.showStock,
    show_focal: darkroom.showFocal,
    show_exposure: darkroom.showExposure,
    show_date: darkroom.showDate,
    date_stamp_style: darkroom.dateStampStyle,
    date_stamp: darkroom.dateStampStyle !== "off",
    interactive: Boolean(interactive),
  };
}

/**
 * Single-flight coalescing preview scheduler:
 * - While dragging sliders -> `mode = "fast"` (560px, ~20ms live drag, zero RPC stacking!)
 * - On release / 160ms idle -> `mode = "hq"` (1160px sharp settle render)
 */
function scheduleDarkroomRender(immediateOrMode = true) {
  const mode =
    immediateOrMode === "fast" || immediateOrMode === false
      ? "fast"
      : "hq";
  requestDarkroomPreview(mode);
}

function requestDarkroomPreview(mode = "hq") {
  clearTimeout(darkroom.settleTimer);
  if (mode === "fast") {
    darkroom.settleTimer = setTimeout(() => {
      requestDarkroomPreview("hq");
    }, 170);
  }
  if (darkroom.inFlight) {
    darkroom.pendingMode = mode;
    return;
  }
  runDarkroomPreviewLoop(mode);
}

async function runDarkroomPreviewLoop(initialMode) {
  darkroom.inFlight = true;
  let mode = initialMode;
  try {
    while (mode) {
      const photo = darkroom.photos[darkroom.activePhotoIdx];
      if (!photo) break;
      const isFast = mode === "fast";
      mode = null;

      const res = await window.pywebview.api.darkroom_render_preview(
        photo.path,
        darkroom.activeLookId,
        buildDarkroomOpts(isFast)
      );
      if (!res || !res.ok) {
        if (res && !res.ok) showToast("暗房渲染失败：" + res.error, 4000);
      } else {
        $("drEmptyStage").classList.add("hidden");
        $("drCompareBox").classList.remove("hidden");
        $("drImgOrig").src = res.orig_uri;
        $("drImgGraded").src = res.graded_uri;
        $("drCurPhotoName").textContent = photo.name;
        const camTag = photo.camera_film_name ? ` · 机内：${photo.camera_film_name}` : "";
        const modeTag = res.interactive ? "实时" : "高清";
        $("drCurPhotoMeta").textContent = `${res.orig_width}×${res.orig_height} · ${res.look_name}${camTag} · ${res.render_ms}ms (${modeTag})`;
        $("drTagRight").textContent = res.look_name;
        if (res.exif_info && $("drDetectedExifHint")) {
          const ex = res.exif_info;
          const parts = [ex.camera, ex.focal, ex.exposure, ex.date_dot].filter(Boolean);
          $("drDetectedExifHint").textContent = parts.length
            ? `已识别 EXIF：${parts.join(" · ")}`
            : "原图无镜头 EXIF，铭牌将自动隐藏空白参数";
        }
        updateSplitVisuals();
      }

      if (darkroom.pendingMode) {
        mode = darkroom.pendingMode;
        darkroom.pendingMode = null;
      }
    }
  } catch (e) {
    showToast("暗房预览异常：" + e, 4000);
  } finally {
    darkroom.inFlight = false;
    if (darkroom.pendingMode) {
      const next = darkroom.pendingMode;
      darkroom.pendingMode = null;
      runDarkroomPreviewLoop(next);
    }
  }
}

function applyDarkroomLoadedPhotos(photos, hintText) {
  darkroom.photos = photos || [];
  darkroom.selectedPaths = new Set(darkroom.photos.map((p) => p.path));
  darkroom.activePhotoIdx = darkroom.photos.length > 0 ? 0 : -1;
  $("drMatchHint").textContent = hintText || `已载入 ${darkroom.photos.length} 张照片（只读不改原图）`;
  $("drDoneBar").classList.add("hidden");
  renderDarkroomPhotoList();
  if (darkroom.activePhotoIdx >= 0) {
    selectDarkroomPhoto(0);
  }
}

async function darkroomScanSd(silent = false) {
  if (!state.selectedDrive) {
    if (!silent) showToast("请先插入佳能 SD 卡（或在工作台刷新盘符）", 3500);
    return;
  }
  const btn = $("btnDrScanSd");
  btn.disabled = true;
  btn.textContent = "读取中...";
  try {
    const res = await window.pywebview.api.darkroom_scan_sd(state.selectedDrive);
    if (!res || !res.ok) {
      if (!silent) showToast(res?.error || "读取 SD 卡失败", 3500);
      return;
    }
    const hint = res.matched_count > 0
      ? `SD 卡 ${res.total} 张 · ${res.matched_count} 张自动匹配 81 波长胶卷`
      : `SD 卡 ${res.total} 张（只读不改 DCIM 原图）`;
    applyDarkroomLoadedPhotos(res.photos || [], hint);
    if (!silent) {
      showToast(res.total > 0 ? `已载入 SD 卡 ${res.total} 张照片` : (res.message || "SD 卡中暂无照片"));
    }
  } catch (e) {
    if (!silent) showToast("读取 SD 卡异常：" + e);
  } finally {
    btn.disabled = false;
    btn.textContent = "读 SD 卡";
  }
}

async function runDarkroomExport(items, useCameraRoll) {
  if (darkroom.busy || !items.length) return;
  darkroom.busy = true;
  updateDarkroomButtons();
  $("drProgWrap").classList.remove("hidden");
  $("drDoneBar").classList.add("hidden");
  $("drProgFill").style.width = "4%";
  $("drProgPct").textContent = "4%";
  $("drProgMsg").textContent = `正在全浮点暗房冲扫 ${items.length} 张照片...`;

  try {
    const res = await window.pywebview.api.darkroom_export_photos(
      items,
      darkroom.activeLookId,
      useCameraRoll,
      darkroom.customOutDir || "",
      buildDarkroomOpts()
    );
    if (res && res.ok) {
      darkroom.lastOutDir = res.out_dir || "";
      $("drDoneText").textContent = `已完成冲扫 ${res.exported_count} 张`;
      $("drDoneBar").classList.remove("hidden");
      showToast(`暗房冲扫完成：${res.exported_count} 张已保存到成品目录`, 4200);
    } else {
      showToast(res?.error || "导出失败", 4500);
    }
  } catch (e) {
    showToast("导出异常：" + e, 4500);
  } finally {
    darkroom.busy = false;
    updateDarkroomButtons();
  }
}

function syncDarkroomSliderLabels() {
  $("valDrKelvin").textContent = `${darkroom.kelvin}K`;
  $("valDrTint").textContent = `${darkroom.tint > 0 ? "+" : ""}${darkroom.tint}`;
  $("valDrEnlM").textContent = `${darkroom.enlargerM > 0 ? "+" : ""}${darkroom.enlargerM} CC`;
  $("valDrEnlY").textContent = `${darkroom.enlargerY > 0 ? "+" : ""}${darkroom.enlargerY} CC`;
  $("valDrStrength").textContent = `${darkroom.strength}%`;
  const ev = darkroom.exposureEv;
  $("valDrEv").textContent = `${ev > 0 ? "+" : ""}${ev.toFixed(2)} EV`;
  $("valDrHalation").textContent = `${darkroom.halationPct}%`;
  $("valDrDiffusion").textContent = `${darkroom.diffusionPct}%`;
  $("valDrBloom").textContent = `${darkroom.bloomPct}%`;
  if ($("valDrDreamGlow")) $("valDrDreamGlow").textContent = `${darkroom.dreamGlowPct}%`;
  if ($("valDrGlow")) $("valDrGlow").textContent = `${darkroom.glowPct}%`;
  if ($("valDrContrast")) $("valDrContrast").textContent = `${darkroom.contrastVal > 0 ? "+" : ""}${darkroom.contrastVal}`;
  if ($("valDrHighlights")) $("valDrHighlights").textContent = `${darkroom.highlightsVal > 0 ? "+" : ""}${darkroom.highlightsVal}`;
  if ($("valDrShadows")) $("valDrShadows").textContent = `${darkroom.shadowsVal > 0 ? "+" : ""}${darkroom.shadowsVal}`;
  if ($("valDrSaturation")) $("valDrSaturation").textContent = `${darkroom.saturationVal > 0 ? "+" : ""}${darkroom.saturationVal}`;
  if ($("valDrClarity")) $("valDrClarity").textContent = `${darkroom.clarityVal > 0 ? "+" : ""}${darkroom.clarityVal}`;
  if ($("valDrFade")) $("valDrFade").textContent = `${darkroom.fadePct}%`;
  $("valDrGrain").textContent = `${darkroom.grainPct}%`;
  $("valDrVignette").textContent = `${darkroom.vignettePct}%`;
}

function bindDarkroomEvents() {
  $("btnDrScanSd").addEventListener("click", () => darkroomScanSd(false));
  $("btnDrEmptySd").addEventListener("click", () => darkroomScanSd(false));

  const pickLocal = async () => {
    const res = await window.pywebview.api.darkroom_pick_photos();
    if (!res || res.cancelled) return;
    if (!res.ok) {
      showToast(res.error || "导入照片失败", 3500);
      return;
    }
    applyDarkroomLoadedPhotos(res.photos || [], `已导入本地 ${res.total} 张照片（只读不改原图）`);
  };
  $("btnDrPickPhotos").addEventListener("click", pickLocal);
  $("btnDrEmptyLocal").addEventListener("click", pickLocal);

  $("btnDrPickFolder").addEventListener("click", async () => {
    const res = await window.pywebview.api.darkroom_pick_folder();
    if (!res || res.cancelled) return;
    if (!res.ok) {
      showToast(res.error || "打开文件夹失败", 3500);
      return;
    }
    applyDarkroomLoadedPhotos(res.photos || [], `已导入文件夹 ${res.total} 张照片（只读不改原图）`);
  });

  $("btnDrSelectAll").addEventListener("click", () => {
    const allSel = darkroom.photos.length > 0 && darkroom.photos.every((p) => darkroom.selectedPaths.has(p.path));
    if (allSel) darkroom.selectedPaths.clear();
    else darkroom.photos.forEach((p) => darkroom.selectedPaths.add(p.path));
    renderDarkroomPhotoList();
  });

  $("btnDrClearList").addEventListener("click", () => {
    applyDarkroomLoadedPhotos([], "只读原图，绝不修改 DCIM 目录");
  });

  $("drLookGroupSeg").querySelectorAll(".seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      darkroom.activeGroup = btn.dataset.grp;
      $("drLookGroupSeg").querySelectorAll(".seg-opt").forEach((b) => b.classList.toggle("active", b === btn));
      renderDarkroomLooks();
    });
  });

  $("drLookSearch").addEventListener("input", (e) => {
    darkroom.searchQuery = e.target.value.trim();
    renderDarkroomLooks();
  });

  $("selDrPaper").addEventListener("change", (e) => {
    darkroom.paperId = e.target.value;
    scheduleDarkroomRender(true);
  });

  $("selDrFinish").addEventListener("change", (e) => {
    darkroom.finishId = e.target.value;
    scheduleDarkroomRender(true);
  });

  $("drBwGradeSeg").querySelectorAll(".seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      darkroom.bwGrade = btn.dataset.grade;
      $("drBwGradeSeg").querySelectorAll(".seg-opt").forEach((b) => b.classList.toggle("active", b === btn));
      $("valDrBwGrade").textContent = `${darkroom.bwGrade} 号反差`;
      scheduleDarkroomRender(true);
    });
  });

  $("drFormatSeg").querySelectorAll(".seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      darkroom.filmFormat = btn.dataset.fmt;
      $("drFormatSeg").querySelectorAll(".seg-opt").forEach((b) => b.classList.toggle("active", b === btn));
      scheduleDarkroomRender(true);
    });
  });

  const bindRange = (id, key, parseFn) => {
    const el = $(id);
    if (!el) return;
    el.addEventListener("input", (e) => {
      darkroom[key] = parseFn(e.target.value);
      syncDarkroomSliderLabels();
      requestDarkroomPreview("fast");
    });
    el.addEventListener("change", (e) => {
      darkroom[key] = parseFn(e.target.value);
      syncDarkroomSliderLabels();
      requestDarkroomPreview("hq");
    });
  };
  bindRange("rngDrKelvin", "kelvin", Number);
  bindRange("rngDrTint", "tint", Number);
  bindRange("rngDrEnlM", "enlargerM", Number);
  bindRange("rngDrEnlY", "enlargerY", Number);
  bindRange("rngDrStrength", "strength", Number);
  bindRange("rngDrEv", "exposureEv", parseFloat);
  bindRange("rngDrHalation", "halationPct", Number);
  bindRange("rngDrDiffusion", "diffusionPct", Number);
  bindRange("rngDrBloom", "bloomPct", Number);
  bindRange("rngDrDreamGlow", "dreamGlowPct", Number);
  bindRange("rngDrGlow", "glowPct", Number);
  bindRange("rngDrContrast", "contrastVal", Number);
  bindRange("rngDrHighlights", "highlightsVal", Number);
  bindRange("rngDrShadows", "shadowsVal", Number);
  bindRange("rngDrSaturation", "saturationVal", Number);
  bindRange("rngDrClarity", "clarityVal", Number);
  bindRange("rngDrFade", "fadePct", Number);
  bindRange("rngDrGrain", "grainPct", Number);
  bindRange("rngDrVignette", "vignettePct", Number);

  $("selDrFrameStyle").addEventListener("change", (e) => {
    darkroom.frameStyle = e.target.value || "off";
    saveDarkroomPrefs();
    syncDarkroomFramePanel();
    requestDarkroomPreview("hq");
  });

  $("chkDrPlateEnabled").addEventListener("change", (e) => {
    darkroom.plateEnabled = e.target.checked;
    saveDarkroomPrefs();
    syncDarkroomFramePanel();
    requestDarkroomPreview("hq");
  });

  $("inpDrSignature").addEventListener("input", (e) => {
    darkroom.signature = e.target.value;
    saveDarkroomPrefs();
    requestDarkroomPreview("fast");
  });
  $("inpDrSignature").addEventListener("change", (e) => {
    darkroom.signature = e.target.value;
    saveDarkroomPrefs();
    requestDarkroomPreview("hq");
  });

  [
    ["chkDrShowStock", "showStock"],
    ["chkDrShowFocal", "showFocal"],
    ["chkDrShowExposure", "showExposure"],
    ["chkDrShowDate", "showDate"],
  ].forEach(([elId, key]) => {
    $(elId).addEventListener("change", (e) => {
      darkroom[key] = e.target.checked;
      saveDarkroomPrefs();
      requestDarkroomPreview("hq");
    });
  });

  $("selDrDateStamp").addEventListener("change", (e) => {
    darkroom.dateStampStyle = e.target.value || "off";
    saveDarkroomPrefs();
    requestDarkroomPreview("hq");
  });

  // Custom Presets Save UI
  if ($("btnDrToggleSavePreset")) {
    $("btnDrToggleSavePreset").addEventListener("click", () => {
      $("drPresetSaveRow").classList.toggle("hidden");
      if (!$("drPresetSaveRow").classList.contains("hidden")) {
        $("inpDrPresetName").focus();
      }
    });
  }
  if ($("btnDrConfirmSavePreset")) {
    $("btnDrConfirmSavePreset").addEventListener("click", () => {
      const name = ($("inpDrPresetName").value || "").trim();
      if (!name) {
        showToast("请输入预设名称");
        return;
      }
      const preset = {
        name,
        activeLookId: darkroom.activeLookId,
        paperId: darkroom.paperId,
        finishId: darkroom.finishId,
        bwGrade: darkroom.bwGrade,
        filmFormat: darkroom.filmFormat,
        kelvin: darkroom.kelvin,
        tint: darkroom.tint,
        enlargerM: darkroom.enlargerM,
        enlargerY: darkroom.enlargerY,
        strength: darkroom.strength,
        exposureEv: darkroom.exposureEv,
        halationPct: darkroom.halationPct,
        diffusionPct: darkroom.diffusionPct,
        bloomPct: darkroom.bloomPct,
        dreamGlowPct: darkroom.dreamGlowPct,
        glowPct: darkroom.glowPct,
        contrastVal: darkroom.contrastVal,
        highlightsVal: darkroom.highlightsVal,
        shadowsVal: darkroom.shadowsVal,
        saturationVal: darkroom.saturationVal,
        clarityVal: darkroom.clarityVal,
        fadePct: darkroom.fadePct,
        grainPct: darkroom.grainPct,
        vignettePct: darkroom.vignettePct,
        frameStyle: darkroom.frameStyle,
        dateStampStyle: darkroom.dateStampStyle,
        signature: darkroom.signature,
      };
      const existingIdx = darkroom.customPresets.findIndex((x) => x.name === name);
      if (existingIdx >= 0) darkroom.customPresets[existingIdx] = preset;
      else darkroom.customPresets.unshift(preset);
      saveDarkroomCustomPresets();
      renderDarkroomPresets();
      $("inpDrPresetName").value = "";
      $("drPresetSaveRow").classList.add("hidden");
      showToast(`已保存预设「${name}」`);
    });
  }

  // Custom Export Directory Picker
  if ($("btnDrPickOutDir")) {
    $("btnDrPickOutDir").addEventListener("click", async () => {
      const res = await window.pywebview.api.darkroom_pick_export_dir();
      if (!res || res.cancelled) return;
      if (!res.ok) {
        showToast(res.error || "选择目录失败", 4000);
        return;
      }
      darkroom.customOutDir = res.dir || "";
      try {
        localStorage.setItem("tred_dr_export_dir", darkroom.customOutDir);
      } catch (_) {}
      syncDarkroomOutDirLabel();
      showToast(`导出目录已设为：${darkroom.customOutDir}`);
    });
  }
  if ($("btnDrResetOutDir")) {
    $("btnDrResetOutDir").addEventListener("click", () => {
      darkroom.customOutDir = "";
      try {
        localStorage.removeItem("tred_dr_export_dir");
      } catch (_) {}
      syncDarkroomOutDirLabel();
      showToast("已恢复默认导出目录");
    });
  }

  // Drag-and-Drop Photos directly into Darkroom
  const drView = $("viewDarkroom");
  const drOverlay = $("drDropOverlay");
  let drDragDepth = 0;
  drView.addEventListener("dragenter", (e) => {
    e.preventDefault();
    drDragDepth += 1;
    if (drOverlay) drOverlay.classList.remove("hidden");
  });
  drView.addEventListener("dragover", (e) => {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
  });
  drView.addEventListener("dragleave", (e) => {
    e.preventDefault();
    drDragDepth = Math.max(0, drDragDepth - 1);
    if (drDragDepth === 0 && drOverlay) drOverlay.classList.add("hidden");
  });
  drView.addEventListener("drop", async (e) => {
    e.preventDefault();
    drDragDepth = 0;
    if (drOverlay) drOverlay.classList.add("hidden");
    const files = Array.from(e.dataTransfer?.files || []);
    if (!files.length) return;
    const directPaths = files.map((f) => f.path).filter(Boolean);
    if (directPaths.length) {
      const res = await window.pywebview.api.darkroom_load_paths(directPaths);
      if (res && res.ok) {
        applyDarkroomLoadedPhotos(res.photos || [], `已拖入 ${res.total} 张照片（只读不改原图）`);
        showToast(`已导入拖入的 ${res.total} 张照片`);
      } else {
        showToast(res?.error || "导入失败");
      }
      return;
    }
    showToast(`正在读取拖入的 ${files.length} 张图片...`, 2000);
    const readOne = (file) =>
      new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve({ name: file.name, data_b64: String(reader.result || "") });
        reader.onerror = () => resolve(null);
        reader.readAsDataURL(file);
      });
    const payload = (await Promise.all(files.slice(0, 30).map(readOne))).filter(Boolean);
    const res = await window.pywebview.api.darkroom_import_dropped_files(payload);
    if (res && res.ok) {
      applyDarkroomLoadedPhotos(res.photos || [], `已拖入 ${res.total} 张照片（只读不改原图）`);
      showToast(`已导入拖入的 ${res.total} 张照片`);
    } else {
      showToast(res?.error || "拖入的文件不是支持的图片格式", 3600);
    }
  });

  // Darkroom Keyboard Shortcuts (←/→ prev/next, Space hold original, Ctrl+S export current)
  window.addEventListener("keydown", (e) => {
    if (!$("viewDarkroom") || !$("viewDarkroom").classList.contains("active")) return;
    const tag = (e.target && e.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.key === "ArrowLeft" && darkroom.photos.length > 1) {
      e.preventDefault();
      const next = (darkroom.activePhotoIdx - 1 + darkroom.photos.length) % darkroom.photos.length;
      selectDarkroomPhoto(next);
    } else if (e.key === "ArrowRight" && darkroom.photos.length > 1) {
      e.preventDefault();
      const next = (darkroom.activePhotoIdx + 1) % darkroom.photos.length;
      selectDarkroomPhoto(next);
    } else if (e.code === "Space" && darkroom.photos.length > 0) {
      e.preventDefault();
      if (!darkroom.holdingOrig) {
        darkroom.holdingOrig = true;
        updateSplitVisuals();
      }
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      const cur = darkroom.photos[darkroom.activePhotoIdx];
      if (cur && !darkroom.busy) runDarkroomExport([cur], false);
    }
  });
  window.addEventListener("keyup", (e) => {
    if (e.code === "Space" && darkroom.holdingOrig) {
      darkroom.holdingOrig = false;
      updateSplitVisuals();
    }
  });

  $("btnDrResetOptics").addEventListener("click", () => {
    darkroom.kelvin = 5500;
    darkroom.tint = 0;
    darkroom.enlargerM = 0;
    darkroom.enlargerY = 0;
    darkroom.strength = 100;
    darkroom.exposureEv = 0.0;
    darkroom.halationPct = 100;
    darkroom.diffusionPct = 30;
    darkroom.bloomPct = 60;
    darkroom.dreamGlowPct = 0;
    darkroom.glowPct = 0;
    darkroom.contrastVal = 0;
    darkroom.highlightsVal = 0;
    darkroom.shadowsVal = 0;
    darkroom.saturationVal = 0;
    darkroom.clarityVal = 0;
    darkroom.fadePct = 0;
    darkroom.grainPct = 100;
    darkroom.vignettePct = 100;
    darkroom.filmFormat = "35mm";
    $("rngDrKelvin").value = "5500";
    $("rngDrTint").value = "0";
    $("rngDrEnlM").value = "0";
    $("rngDrEnlY").value = "0";
    $("rngDrStrength").value = "100";
    $("rngDrEv").value = "0";
    $("rngDrHalation").value = "100";
    $("rngDrDiffusion").value = "30";
    $("rngDrBloom").value = "60";
    if ($("rngDrDreamGlow")) $("rngDrDreamGlow").value = "0";
    if ($("rngDrGlow")) $("rngDrGlow").value = "0";
    if ($("rngDrContrast")) $("rngDrContrast").value = "0";
    if ($("rngDrHighlights")) $("rngDrHighlights").value = "0";
    if ($("rngDrShadows")) $("rngDrShadows").value = "0";
    if ($("rngDrSaturation")) $("rngDrSaturation").value = "0";
    if ($("rngDrClarity")) $("rngDrClarity").value = "0";
    if ($("rngDrFade")) $("rngDrFade").value = "0";
    $("rngDrGrain").value = "100";
    $("rngDrVignette").value = "100";
    $("drFormatSeg").querySelectorAll(".seg-opt").forEach((b) => b.classList.toggle("active", b.dataset.fmt === "35mm"));
    syncDarkroomSliderLabels();
    requestDarkroomPreview("hq");
  });

  $("btnDrJumpFrame").addEventListener("click", () => {
    const panel = $("drFramePanel");
    if (panel) {
      panel.scrollIntoView({ behavior: "smooth", block: "center" });
      panel.classList.add("dr-flash");
      setTimeout(() => panel.classList.remove("dr-flash"), 900);
    }
  });

  $("btnDrSplitToggle").addEventListener("click", () => {
    darkroom.splitMode = !darkroom.splitMode;
    $("btnDrSplitToggle").classList.toggle("active", darkroom.splitMode);
    updateSplitVisuals();
  });

  const setHold = (on) => {
    darkroom.holdingOrig = on;
    updateSplitVisuals();
  };
  $("btnDrHoldOrig").addEventListener("mousedown", () => setHold(true));
  $("btnDrHoldOrig").addEventListener("mouseup", () => setHold(false));
  $("btnDrHoldOrig").addEventListener("mouseleave", () => {
    if (darkroom.holdingOrig) setHold(false);
  });

  const updateSplitFromMouse = (e) => {
    if (!darkroom.splitMode) return;
    const rect = $("drCompareBox").getBoundingClientRect();
    if (!rect.width) return;
    const pct = ((e.clientX - rect.left) / rect.width) * 100;
    darkroom.splitPct = Math.max(2, Math.min(98, pct));
    updateSplitVisuals();
  };
  $("drCompareBox").addEventListener("mousedown", (e) => {
    if (!darkroom.splitMode) return;
    darkroom.draggingSplit = true;
    updateSplitFromMouse(e);
  });
  window.addEventListener("mousemove", (e) => {
    if (darkroom.draggingSplit) updateSplitFromMouse(e);
  });
  window.addEventListener("mouseup", () => {
    darkroom.draggingSplit = false;
  });

  $("btnDrExportOne").addEventListener("click", () => {
    const cur = darkroom.photos[darkroom.activePhotoIdx];
    if (!cur) return;
    runDarkroomExport([cur], false);
  });

  $("btnDrExportBatch").addEventListener("click", () => {
    const items = darkroom.photos.filter((p) => darkroom.selectedPaths.has(p.path));
    if (!items.length) return;
    runDarkroomExport(items, $("chkDrAutoRoll").checked);
  });

  $("btnDrOpenOut").addEventListener("click", () => {
    if (darkroom.lastOutDir) {
      window.pywebview.api.darkroom_open_folder(darkroom.lastOutDir);
    }
  });
}

/* ==========================================================================
   VIEW 5: SECRET EASTER EGGS VAULT (3-CLICK INTERACTIVE UNLOCK)
   ========================================================================== */
const eggVault = {
  clicks: 0,
  unlocked: false,
  eggs: [],
  selectedIds: new Set(["egg_dust", "egg_cat", "egg_talk", "egg_36ex"]),
};

function handleEggSecretTap() {
  if (eggVault.unlocked) {
    switchTab("eggs");
    return;
  }
  eggVault.clicks += 1;
  const trigger = $("tabEggs");
  if (trigger) {
    trigger.classList.remove("jiggle");
    void trigger.offsetWidth;
    trigger.classList.add("jiggle");
  }
  const p1 = $("eggPip1");
  const p2 = $("eggPip2");
  const p3 = $("eggPip3");
  if (eggVault.clicks === 1) {
    if (p1) p1.className = "lit-1";
    showToast("胶卷暗盒微微松动了… (1/3)", 2000);
  } else if (eggVault.clicks === 2) {
    if (p1) p1.className = "lit-1";
    if (p2) p2.className = "lit-2";
    showToast("咔哒——快门弹簧响了一声，再点一下 (2/3)", 2000);
  } else {
    if (p1) p1.className = "lit-1";
    if (p2) p2.className = "lit-2";
    if (p3) p3.className = "lit-3";
    eggVault.unlocked = true;
    if (trigger) trigger.classList.add("unlocked");
    if ($("tabEggsLabel")) $("tabEggsLabel").textContent = "暗盒彩蛋";
    if ($("eggPips")) $("eggPips").classList.add("hidden");
    if ($("navEggCount")) $("navEggCount").classList.remove("hidden");
    showToast(`已打开神秘暗盒 · ${eggVault.eggs.length || 10} 枚未知彩蛋已就绪`, 3200);
    switchTab("eggs");
  }
}

async function refreshEggsView() {
  try {
    const res = await window.pywebview.api.get_eggs_catalog(state.selectedDrive || "");
    if (!res || !res.ok) return;
    eggVault.eggs = res.eggs || [];

    const badge = $("eggsSdBadge");
    if (!res.has_sd) {
      badge.textContent = "未插入 SD 卡";
    } else if (!res.has_chdk) {
      badge.textContent = `${res.drive} · 未安装 CHDK 固件`;
    } else {
      badge.textContent = `${res.drive} · 可自由装入/移除彩蛋`;
    }

    $("btnInstallSelectedEggs").disabled = !(res.has_sd && res.has_chdk);

    const grid = $("eggsGrid");
    grid.innerHTML = eggVault.eggs
      .map((e) => {
        const checked = eggVault.selectedIds.has(e.id) || e.installed;
        if (e.installed) eggVault.selectedIds.add(e.id);
        return `
          <div class="egg-card ${e.installed ? "installed" : ""}">
            <div class="egg-card-top">
              <label class="egg-check-label">
                <input type="checkbox" class="egg-chk" data-eid="${escapeHtml(e.id)}" ${checked ? "checked" : ""} />
                <span class="egg-code">${escapeHtml(e.code)}</span>
                <span>${escapeHtml(e.name)}</span>
              </label>
              <span class="egg-tag">${escapeHtml(e.tag)}</span>
            </div>
            <div class="egg-teaser">${escapeHtml(e.teaser)}</div>
            <div class="egg-card-foot">
              <div class="egg-file-meta">
                <span class="egg-fname">${escapeHtml(e.filename)}</span>
                <span class="egg-ctrl-hint">· ${escapeHtml(e.controls)}</span>
              </div>
              <div class="egg-card-btns">
                ${
                  e.installed
                    ? `<span class="status-on">已装入</span>
                       <button class="ctrl-btn btn-xs btn-rm-egg" data-eid="${escapeHtml(e.id)}">移除</button>`
                    : `<button class="ctrl-btn btn-xs btn-add-one-egg" data-eid="${escapeHtml(e.id)}" ${res.has_chdk ? "" : "disabled"}>单独写入</button>`
                }
              </div>
            </div>
          </div>`;
      })
      .join("");

    grid.querySelectorAll(".egg-chk").forEach((chk) => {
      chk.addEventListener("change", (ev) => {
        const id = ev.target.dataset.eid;
        if (ev.target.checked) eggVault.selectedIds.add(id);
        else eggVault.selectedIds.delete(id);
      });
    });

    grid.querySelectorAll(".btn-add-one-egg").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const r = await window.pywebview.api.install_eggs(state.selectedDrive, [btn.dataset.eid]);
        showToast(r?.message || r?.error || "已写入彩蛋", 3600);
        refreshEggsView();
      });
    });

    grid.querySelectorAll(".btn-rm-egg").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const r = await window.pywebview.api.remove_egg(state.selectedDrive, btn.dataset.eid);
        showToast(r?.message || r?.error || "已移除彩蛋", 3200);
        eggVault.selectedIds.delete(btn.dataset.eid);
        refreshEggsView();
      });
    });
  } catch (err) {
    console.error("Eggs view error:", err);
  }
}

function bindEggVaultEvents() {
  const tabBtn = $("tabEggs");
  if (tabBtn) tabBtn.addEventListener("click", handleEggSecretTap);
  const logoImg = $("tredBrandTriggerImg");
  if (logoImg) logoImg.addEventListener("click", handleEggSecretTap);
  const brandDiv = $("tredBrandTrigger");
  if (brandDiv) brandDiv.addEventListener("click", handleEggSecretTap);

  $("btnToggleAllEggs").addEventListener("click", () => {
    const allSel = eggVault.eggs.length > 0 && eggVault.eggs.every((e) => eggVault.selectedIds.has(e.id));
    if (allSel) {
      eggVault.selectedIds.clear();
    } else {
      eggVault.eggs.forEach((e) => eggVault.selectedIds.add(e.id));
    }
    $("btnToggleAllEggs").textContent = allSel ? "全选" : "取消全选";
    document.querySelectorAll(".egg-chk").forEach((chk) => {
      chk.checked = eggVault.selectedIds.has(chk.dataset.eid);
    });
  });

  $("btnInstallSelectedEggs").addEventListener("click", async () => {
    const ids = Array.from(eggVault.selectedIds);
    if (!ids.length) {
      showToast("请至少勾选 1 枚彩蛋");
      return;
    }
    const r = await window.pywebview.api.install_eggs(state.selectedDrive, ids);
    showToast(r?.message || r?.error || "彩蛋已写入", 4200);
    refreshEggsView();
  });
}

/* ==========================================================================
   VIEW 2B: DOUBLE EXPOSURE WORKSHOP (1:1 Port of TRED App)
   ========================================================================== */
const dxState = {
  modes: [],
  gates: [],
  photo1: null,
  photo2: null,
  mode: "SCREEN",
  balance: 50,
  gateId: "ORIGINAL",
  flip1H: false,
  flip2H: false,
  lookId: "none",
  dreamGlowPct: 0,
  frameStyle: "off",
  signature: "",
  inFlight: false,
  pendingMode: null,
  settleTimer: null,
  lastOutDir: "",
  ready: false,
};

function ensureDoubleExpReady() {
  if (!dxState.ready) {
    dxState.ready = true;
    populateDoubleExpControls();
  }
  renderDxModes();
  renderDxSlots();
}

function populateDoubleExpControls() {
  const gateSel = $("selDxGate");
  if (gateSel && dxState.gates.length) {
    gateSel.innerHTML = dxState.gates
      .map((g) => `<option value="${escapeHtml(g.id)}">${escapeHtml(g.label)}</option>`)
      .join("");
    gateSel.value = dxState.gateId;
  }
  const lookSel = $("selDxLook");
  if (lookSel) {
    const opts = ['<option value="none">原图直混（不叠胶片）</option>'].concat(
      (darkroom.looks || []).map((l) => `<option value="${escapeHtml(l.id)}">${escapeHtml(l.name)} · ${escapeHtml(l.shortTag || "")}</option>`)
    );
    lookSel.innerHTML = opts.join("");
    lookSel.value = dxState.lookId;
  }
  const frameSel = $("selDxFrame");
  if (frameSel && darkroom.frames.length) {
    frameSel.innerHTML = darkroom.frames
      .map((f) => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.name)}</option>`)
      .join("");
    frameSel.value = dxState.frameStyle;
  }
}

function renderDxModes() {
  const grid = $("dxModeGrid");
  if (!grid) return;
  const list = dxState.modes.length
    ? dxState.modes
    : [
        { id: "SCREEN", label: "滤色剪影", desc: "经典人像剪影重曝" },
        { id: "ADDITIVE", label: "胶片叠加", desc: "35mm 线性光量累加" },
        { id: "BRIGHT", label: "高光优先", desc: "亮部平滑优先叠加" },
        { id: "DARK", label: "暗部刻蚀", desc: "暗部轮廓优先融合" },
        { id: "AVERAGE", label: "柔光叠化", desc: "线性光柔和叠化" },
      ];
  grid.innerHTML = list
    .map(
      (m) =>
        `<button class="dx-mode-btn${m.id === dxState.mode ? " active" : ""}" data-mode="${escapeHtml(m.id)}">${escapeHtml(m.label)}</button>`
    )
    .join("");
  const cur = list.find((m) => m.id === dxState.mode) || list[0];
  if ($("dxModeDesc") && cur) $("dxModeDesc").textContent = cur.desc || "";
  grid.querySelectorAll(".dx-mode-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      dxState.mode = btn.dataset.mode;
      renderDxModes();
      requestDxPreview("hq");
    });
  });
}

function renderDxSlots() {
  const applySlot = (idx, p, flipped) => {
    const img = $(`dxThumbImg${idx}`);
    const empty = $(`dxThumbEmpty${idx}`);
    const nameEl = $(`dxSlotName${idx}`);
    const flipBtn = $(`btnDxFlip${idx}`);
    if (p) {
      img.src = p.thumb || "";
      img.classList.remove("hidden");
      img.style.transform = flipped ? "scaleX(-1)" : "";
      empty.classList.add("hidden");
      nameEl.textContent = p.name || `底片 ${idx}`;
      flipBtn.disabled = false;
      flipBtn.classList.toggle("active", flipped);
    } else {
      img.src = "";
      img.classList.add("hidden");
      empty.classList.remove("hidden");
      nameEl.textContent = idx === 1 ? "底片 ①" : "底片 ②";
      flipBtn.disabled = true;
      flipBtn.classList.remove("active");
    }
  };
  applySlot(1, dxState.photo1, dxState.flip1H);
  applySlot(2, dxState.photo2, dxState.flip2H);
  const ready = Boolean(dxState.photo1 && dxState.photo2);
  if ($("btnDxSwap")) $("btnDxSwap").disabled = !ready;
  if ($("btnDxExport")) $("btnDxExport").disabled = !ready;
  if (!ready) {
    if ($("dxEmptyStage")) $("dxEmptyStage").classList.remove("hidden");
    if ($("dxPreviewImg")) $("dxPreviewImg").classList.add("hidden");
  }
}

function buildDxOpts(interactive = false) {
  return {
    mode: dxState.mode,
    balance: dxState.balance / 100.0,
    gate_id: dxState.gateId,
    flip1_h: dxState.flip1H,
    flip2_h: dxState.flip2H,
    look_id: dxState.lookId,
    dream_glow: dxState.dreamGlowPct / 100.0,
    frame_style: dxState.frameStyle,
    signature: dxState.signature,
    out_dir: darkroom.customOutDir || "",
    interactive: Boolean(interactive),
  };
}

function requestDxPreview(mode = "hq") {
  if (!dxState.photo1 || !dxState.photo2) return;
  clearTimeout(dxState.settleTimer);
  if (mode === "fast") {
    dxState.settleTimer = setTimeout(() => requestDxPreview("hq"), 160);
  }
  if (dxState.inFlight) {
    dxState.pendingMode = mode;
    return;
  }
  runDxPreviewLoop(mode);
}

async function runDxPreviewLoop(initialMode) {
  dxState.inFlight = true;
  let mode = initialMode;
  try {
    while (mode) {
      if (!dxState.photo1 || !dxState.photo2) break;
      const isFast = mode === "fast";
      mode = null;
      const res = await window.pywebview.api.dx_render_preview(
        dxState.photo1.path,
        dxState.photo2.path,
        buildDxOpts(isFast)
      );
      if (res && res.ok) {
        $("dxEmptyStage").classList.add("hidden");
        const img = $("dxPreviewImg");
        img.src = res.data_uri;
        img.classList.remove("hidden");
        $("dxStageMeta").textContent = `${dxState.mode} · ${res.width}×${res.height} · ${res.render_ms}ms (${isFast ? "实时" : "高清"})`;
      } else if (res && res.error) {
        showToast("重曝预览失败：" + res.error, 3600);
      }
      if (dxState.pendingMode) {
        mode = dxState.pendingMode;
        dxState.pendingMode = null;
      }
    }
  } finally {
    dxState.inFlight = false;
  }
}

function bindDoubleExpEvents() {
  const pickSlot = async (slotNum) => {
    const res = await window.pywebview.api.dx_pick_photo(false);
    if (!res || res.cancelled) return;
    if (!res.ok || !res.photos?.length) {
      showToast(res?.error || "选择照片失败");
      return;
    }
    if (slotNum === 1) dxState.photo1 = res.photos[0];
    else dxState.photo2 = res.photos[0];
    renderDxSlots();
    if (dxState.photo1 && dxState.photo2) requestDxPreview("hq");
  };

  const pickTwo = async () => {
    const res = await window.pywebview.api.dx_pick_photo(true);
    if (!res || res.cancelled) return;
    if (!res.ok || !res.photos?.length) {
      showToast(res?.error || "选择照片失败");
      return;
    }
    if (res.photos.length >= 2) {
      dxState.photo1 = res.photos[0];
      dxState.photo2 = res.photos[1];
    } else if (!dxState.photo1) {
      dxState.photo1 = res.photos[0];
      showToast("已载入底片 ①，请再选择底片 ②");
    } else {
      dxState.photo2 = res.photos[0];
    }
    renderDxSlots();
    if (dxState.photo1 && dxState.photo2) requestDxPreview("hq");
  };

  if ($("dxThumbBox1")) $("dxThumbBox1").addEventListener("click", () => pickSlot(1));
  if ($("dxThumbBox2")) $("dxThumbBox2").addEventListener("click", () => pickSlot(2));
  if ($("btnDxPickTwo")) $("btnDxPickTwo").addEventListener("click", pickTwo);
  if ($("btnDxEmptyPick")) $("btnDxEmptyPick").addEventListener("click", pickTwo);

  if ($("btnDxSwap")) {
    $("btnDxSwap").addEventListener("click", () => {
      const tmp = dxState.photo1;
      dxState.photo1 = dxState.photo2;
      dxState.photo2 = tmp;
      const tf = dxState.flip1H;
      dxState.flip1H = dxState.flip2H;
      dxState.flip2H = tf;
      renderDxSlots();
      requestDxPreview("hq");
    });
  }
  if ($("btnDxFlip1")) {
    $("btnDxFlip1").addEventListener("click", () => {
      dxState.flip1H = !dxState.flip1H;
      renderDxSlots();
      requestDxPreview("hq");
    });
  }
  if ($("btnDxFlip2")) {
    $("btnDxFlip2").addEventListener("click", () => {
      dxState.flip2H = !dxState.flip2H;
      renderDxSlots();
      requestDxPreview("hq");
    });
  }
  if ($("btnDxClear")) {
    $("btnDxClear").addEventListener("click", () => {
      dxState.photo1 = null;
      dxState.photo2 = null;
      dxState.flip1H = false;
      dxState.flip2H = false;
      $("dxDoneBar").classList.add("hidden");
      renderDxSlots();
    });
  }
  if ($("rngDxBalance")) {
    const syncBal = (mode) => {
      dxState.balance = Number($("rngDxBalance").value || 50);
      $("valDxBalance").textContent = `${100 - dxState.balance}% / ${dxState.balance}%`;
      requestDxPreview(mode);
    };
    $("rngDxBalance").addEventListener("input", () => syncBal("fast"));
    $("rngDxBalance").addEventListener("change", () => syncBal("hq"));
  }
  if ($("selDxGate")) {
    $("selDxGate").addEventListener("change", (e) => {
      dxState.gateId = e.target.value || "ORIGINAL";
      requestDxPreview("hq");
    });
  }
  if ($("selDxLook")) {
    $("selDxLook").addEventListener("change", (e) => {
      dxState.lookId = e.target.value || "none";
      requestDxPreview("hq");
    });
  }
  if ($("rngDxDreamGlow")) {
    const syncGlow = (mode) => {
      dxState.dreamGlowPct = Number($("rngDxDreamGlow").value || 0);
      $("valDxDreamGlow").textContent = `${dxState.dreamGlowPct}%`;
      requestDxPreview(mode);
    };
    $("rngDxDreamGlow").addEventListener("input", () => syncGlow("fast"));
    $("rngDxDreamGlow").addEventListener("change", () => syncGlow("hq"));
  }
  if ($("selDxFrame")) {
    $("selDxFrame").addEventListener("change", (e) => {
      dxState.frameStyle = e.target.value || "off";
      requestDxPreview("hq");
    });
  }
  if ($("inpDxSignature")) {
    $("inpDxSignature").addEventListener("change", (e) => {
      dxState.signature = e.target.value;
      requestDxPreview("hq");
    });
  }
  if ($("btnDxExport")) {
    $("btnDxExport").addEventListener("click", async () => {
      if (!dxState.photo1 || !dxState.photo2) return;
      const btn = $("btnDxExport");
      btn.disabled = true;
      btn.textContent = "正在合成高清重曝...";
      try {
        const res = await window.pywebview.api.dx_export(
          dxState.photo1.path,
          dxState.photo2.path,
          buildDxOpts(false)
        );
        if (res && res.ok) {
          dxState.lastOutDir = res.out_dir || "";
          $("dxDoneText").textContent = `已导出 ${res.width}×${res.height}`;
          $("dxDoneBar").classList.remove("hidden");
          showToast("高清双图重曝作品已保存（含原图 EXIF）", 4000);
        } else {
          showToast(res?.error || "导出失败", 4000);
        }
      } finally {
        btn.disabled = false;
        btn.textContent = "导出高清重曝作品";
      }
    });
  }
  if ($("btnDxOpenOut")) {
    $("btnDxOpenOut").addEventListener("click", () => {
      if (dxState.lastOutDir) window.pywebview.api.darkroom_open_folder(dxState.lastOutDir);
    });
  }
}

/* ==========================================================================
   VIEW 2C: CHDK HIDDEN PRO FEATURES ONE-CLICK UNLOCK
   ========================================================================== */
const chdkPro = {
  features: [],
  scripts: [],
  selectedFeatures: new Set(["raw_dng", "zebra", "histogram", "pro_osd"]),
  selectedScripts: new Set(["pro_shutter", "pro_lapse", "pro_hdr", "pro_motion"]),
  hasSd: false,
  hasChdk: false,
};

async function refreshChdkProView() {
  try {
    const res = await window.pywebview.api.chdk_pro_status(state.selectedDrive || "");
    if (!res || !res.ok) return;
    chdkPro.features = res.features || chdkPro.features;
    chdkPro.scripts = res.scripts || chdkPro.scripts;
    chdkPro.hasSd = Boolean(res.has_sd);
    chdkPro.hasChdk = Boolean(res.has_chdk);

    const badge = $("proSdBadge");
    if (!res.has_sd) badge.textContent = "未检测到 SD 卡";
    else if (!res.has_chdk) badge.textContent = `${res.drive} · 请先在工作台安装 CHDK 固件`;
    else badge.textContent = `${res.drive} · ${res.unlock_installed ? "已写解锁脚本" : "就绪，可写入解锁脚本"}`;

    $("btnProDeploy").disabled = !(res.has_sd && res.has_chdk);
    renderChdkPro();
  } catch (e) {
    showToast("加载 CHDK 隐藏功能列表失败：" + e);
  }
}

function renderChdkPro() {
  const fGrid = $("chdkProFeaturesGrid");
  if (fGrid) {
    fGrid.innerHTML = chdkPro.features
      .map((f) => {
        const chk = chdkPro.selectedFeatures.has(f.id);
        return `
          <div class="pro-card${chk ? " checked" : ""}">
            <div class="pro-card-top">
              <label class="pro-card-title">
                <input type="checkbox" class="pro-feat-chk" data-fid="${escapeHtml(f.id)}" ${chk ? "checked" : ""} />
                <span>${escapeHtml(f.name)}</span>
              </label>
              <span class="pro-tag">${escapeHtml(f.tag)}</span>
            </div>
            <div class="pro-desc">${escapeHtml(f.desc)}</div>
            <div class="pro-how-box"><strong>上机怎么用：</strong>${escapeHtml(f.how_to_use)}</div>
          </div>`;
      })
      .join("");
    fGrid.querySelectorAll(".pro-feat-chk").forEach((el) => {
      el.addEventListener("change", () => {
        if (el.checked) chdkPro.selectedFeatures.add(el.dataset.fid);
        else chdkPro.selectedFeatures.delete(el.dataset.fid);
        renderChdkPro();
      });
    });
  }

  const sGrid = $("chdkProScriptsGrid");
  if (sGrid) {
    sGrid.innerHTML = chdkPro.scripts
      .map((s) => {
        const chk = chdkPro.selectedScripts.has(s.id);
        return `
          <div class="pro-script-card${s.installed ? " installed" : ""}">
            <div class="pro-card-top">
              <label class="pro-card-title">
                <input type="checkbox" class="pro-sc-chk" data-sid="${escapeHtml(s.id)}" ${chk ? "checked" : ""} />
                <span>${escapeHtml(s.name)}</span>
              </label>
              <span class="game-file">${escapeHtml(s.filename)}${s.installed ? " · 已装" : ""}</span>
            </div>
            <div class="pro-desc">${escapeHtml(s.desc)}</div>
            <div class="pro-script-ctrl">${escapeHtml(s.controls)}</div>
          </div>`;
      })
      .join("");
    sGrid.querySelectorAll(".pro-sc-chk").forEach((el) => {
      el.addEventListener("change", () => {
        if (el.checked) chdkPro.selectedScripts.add(el.dataset.sid);
        else chdkPro.selectedScripts.delete(el.dataset.sid);
      });
    });
  }
}

function bindChdkProEvents() {
  if ($("btnProSelectRec")) {
    $("btnProSelectRec").addEventListener("click", () => {
      chdkPro.selectedFeatures = new Set(["raw_dng", "zebra", "histogram", "pro_osd"]);
      chdkPro.selectedScripts = new Set(["pro_shutter", "pro_lapse", "pro_hdr", "pro_motion"]);
      renderChdkPro();
      showToast("已选中推荐实用组合（RAW + 斑马纹 + 直方图 + 电量 + 4 套专业脚本）");
    });
  }
  if ($("btnProToggleAll")) {
    $("btnProToggleAll").addEventListener("click", () => {
      const allOn = chdkPro.features.length > 0 && chdkPro.features.every((f) => chdkPro.selectedFeatures.has(f.id));
      if (allOn) chdkPro.selectedFeatures.clear();
      else chdkPro.features.forEach((f) => chdkPro.selectedFeatures.add(f.id));
      $("btnProToggleAll").textContent = allOn ? "全选" : "取消全选";
      renderChdkPro();
    });
  }
  if ($("btnProDeploy")) {
    $("btnProDeploy").addEventListener("click", async () => {
      if (!state.selectedDrive) return;
      const fIds = Array.from(chdkPro.selectedFeatures);
      const sIds = Array.from(chdkPro.selectedScripts);
      if (!fIds.length && !sIds.length) {
        showToast("请至少勾选 1 项隐藏功能或脚本");
        return;
      }
      const res = await window.pywebview.api.chdk_pro_deploy(state.selectedDrive, fIds, sIds);
      if (res && res.ok) {
        showToast(res.message || "CHDK 隐藏功能解锁脚本已写入 SD 卡", 5200);
        refreshChdkProView();
      } else {
        showToast(res?.error || "写入失败", 4500);
      }
    });
  }
}

/* ==========================================================================
   VIEW 6: SUPPORT HUB (BEGINNER GUIDE, AUTO DIAGNOSTICS, UPDATER, QQ GROUPS)
   ========================================================================== */
const supportHub = {
  version: "3.4.0",
  qqGroups: [],
  changelog: [],
  activeSub: "guide",
  issueTag: "写卡与机型识别",
  logFilter: "all",
  lastLogs: [],
  lastZipDir: "",
  lastDownloadUrl: "",
  loadedOnce: false,
};

function ensureSupportReady() {
  if (!supportHub.loadedOnce) {
    supportHub.loadedOnce = true;
    renderSupportChangelog();
    renderSupportQqGroups();
  }
  if (supportHub.activeSub === "diag") {
    refreshDiagnostics();
  }
}

function switchSupportSubTab(sub) {
  supportHub.activeSub = sub;
  const map = {
    guide: "supPaneGuide",
    diag: "supPaneDiag",
    update: "supPaneUpdate",
    qq: "supPaneQq",
    donate: "supPaneDonate",
    credits: "supPaneCredits",
  };
  document.querySelectorAll("#supportSubTabs .support-subtab").forEach((b) => {
    b.classList.toggle("active", b.dataset.sub === sub);
  });
  Object.entries(map).forEach(([k, id]) => {
    if ($(id)) $(id).classList.toggle("active", k === sub);
  });
  if (sub === "diag") refreshDiagnostics();
}

async function refreshDiagnostics() {
  try {
    const res = await window.pywebview.api.diag_get_report();
    if (!res || !res.ok) return;
    const h = res.health || {};
    $("diagHealthRow").innerHTML = [
      ["软件版本", h.app_version || `v${supportHub.version}`],
      ["系统", h.os || "Windows"],
      ["内存", h.ram_text || "—"],
      ["系统盘剩余", `${h.disk_free_gb ?? "—"} GB`],
      ["检测 SD 卡", `${h.sd_count ?? 0} 张`],
      ["日志报错数", `${h.error_count ?? 0} 条`],
    ]
      .map(([k, v]) => `<div class="diag-stat-tile"><span>${escapeHtml(k)}</span><strong>${escapeHtml(v)}</strong></div>`)
      .join("");

    const findings = res.findings || [];
    $("diagFindingsList").innerHTML = findings
      .map(
        (f) => `
        <div class="diag-finding sev-${escapeHtml(f.severity || "OK")}">
          <div class="diag-finding-head">
            <span>${escapeHtml(f.title)}</span>
            <span class="diag-sev-badge">${escapeHtml(f.severity || "OK")}</span>
          </div>
          <div class="diag-finding-detail">${escapeHtml(f.detail)}</div>
          <div class="diag-finding-sugg">建议：${escapeHtml(f.suggestion)}</div>
        </div>`
      )
      .join("");

    supportHub.lastLogs = res.logs || [];
    renderDiagLogs();
  } catch (e) {
    showToast("体检异常：" + e);
  }
}

function renderDiagLogs() {
  const box = $("diagLogList");
  if (!box) return;
  const list = supportHub.lastLogs.filter((l) => {
    if (supportHub.logFilter === "err") return l.level === "E" || l.level === "W" || l.level === "ERROR" || l.level === "WARN";
    return true;
  });
  if (!list.length) {
    box.innerHTML = '<div style="color:var(--ink-muted);padding:10px 4px;">暂无符合条件的运行日志</div>';
    return;
  }
  box.innerHTML = list
    .map(
      (l) => `
      <div class="diag-log-line lvl-${escapeHtml((l.level || "I")[0])}">
        <span class="diag-log-ts">${escapeHtml(l.time)}</span>
        <span>[${escapeHtml(l.level)}/${escapeHtml(l.tag)}]</span>
        <span>${escapeHtml(l.message)}</span>
      </div>`
    )
    .join("");
}

function renderSupportChangelog() {
  const box = $("changelogList");
  if (!box) return;
  box.innerHTML = (supportHub.changelog || [])
    .map(
      (c) => `
      <div class="changelog-card">
        <div class="changelog-head">
          <span class="changelog-ver">${escapeHtml(c.version)}</span>
          <span class="changelog-title">${escapeHtml(c.title)}</span>
          <span class="changelog-date">${escapeHtml(c.date)}</span>
        </div>
        <ul>${(c.items || []).map((it) => `<li>${escapeHtml(it)}</li>`).join("")}</ul>
      </div>`
    )
    .join("");
}

function copyTextFallback(text) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).catch(() => {});
  } else {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } catch (_) {}
    document.body.removeChild(ta);
  }
}

function renderSupportQqGroups() {
  const grid = $("qqGroupsGrid");
  if (!grid) return;
  const groups = supportHub.qqGroups.length
    ? supportHub.qqGroups
    : [
        { name: "TRED 交流一群", number: "1139613094", note: "" },
        { name: "TRED 交流二群", number: "985142884", note: "" },
        { name: "TRED 交流三群", number: "1062909891", note: "" },
      ];
  grid.innerHTML = groups
    .map(
      (g) => `
      <div class="qq-card">
        <div class="qq-card-name">${escapeHtml(g.name)}</div>
        <div class="qq-card-num">${escapeHtml(g.number)}</div>
        ${g.note ? `<div class="qq-card-note">${escapeHtml(g.note)}</div>` : ""}
        <button class="ctrl-btn btn-xs btn-copy-qq" data-num="${escapeHtml(g.number)}">复制群号</button>
      </div>`
    )
    .join("");
  grid.querySelectorAll(".btn-copy-qq").forEach((btn) => {
    btn.addEventListener("click", () => {
      const num = btn.dataset.num;
      copyTextFallback(num);
      showToast(`已复制 QQ 群号：${num}`);
    });
  });
}

function bindSupportEvents() {
  document.querySelectorAll("#supportSubTabs .support-subtab").forEach((btn) => {
    btn.addEventListener("click", () => switchSupportSubTab(btn.dataset.sub));
  });
  if ($("btnDonateToQq")) $("btnDonateToQq").addEventListener("click", () => switchSupportSubTab("qq"));
  if ($("btnDonateToCredits")) $("btnDonateToCredits").addEventListener("click", () => switchSupportSubTab("credits"));

  if ($("btnDiagRefresh")) $("btnDiagRefresh").addEventListener("click", refreshDiagnostics);
  if ($("btnDiagClear")) {
    $("btnDiagClear").addEventListener("click", async () => {
      await window.pywebview.api.diag_clear_logs();
      showToast("已清空历史运行日志");
      refreshDiagnostics();
    });
  }

  document.querySelectorAll("#diagIssueTags .ctrl-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      supportHub.issueTag = btn.dataset.tag || "常规问题";
      document.querySelectorAll("#diagIssueTags .ctrl-btn").forEach((b) => b.classList.toggle("active", b === btn));
    });
  });

  document.querySelectorAll("#diagLogFilterSeg .seg-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      supportHub.logFilter = btn.dataset.lvl || "all";
      document.querySelectorAll("#diagLogFilterSeg .seg-opt").forEach((b) => b.classList.toggle("active", b === btn));
      renderDiagLogs();
    });
  });

  if ($("btnDiagExportZip")) {
    $("btnDiagExportZip").addEventListener("click", async () => {
      const note = ($("inpDiagNote").value || "").trim();
      const res = await window.pywebview.api.diag_export_bundle(supportHub.issueTag, note);
      if (res && res.ok) {
        supportHub.lastZipDir = res.out_dir || "";
        $("diagBundleResult").textContent = res.message || `已保存：${res.zip_path}`;
        $("btnDiagOpenZipDir").classList.remove("hidden");
        showToast("诊断反馈 ZIP 已保存到桌面，可直接发到 QQ 群", 4500);
        refreshDiagnostics();
      } else {
        showToast(res?.error || "打包失败", 4000);
      }
    });
  }

  if ($("btnDiagOpenZipDir")) {
    $("btnDiagOpenZipDir").addEventListener("click", () => {
      if (supportHub.lastZipDir) window.pywebview.api.darkroom_open_folder(supportHub.lastZipDir);
    });
  }

  if ($("btnCheckUpdates")) {
    $("btnCheckUpdates").addEventListener("click", async () => {
      const btn = $("btnCheckUpdates");
      btn.disabled = true;
      btn.textContent = "检查中...";
      try {
        const res = await window.pywebview.api.diag_check_updates();
        if (res && res.ok) {
          $("updStatusText").textContent = res.message || "";
          if (res.status === "update_available" && res.download_url) {
            supportHub.lastDownloadUrl = res.download_url;
            $("btnOpenUpdateUrl").classList.remove("hidden");
          } else {
            $("btnOpenUpdateUrl").classList.add("hidden");
          }
          showToast(res.message || "检查完成", 3800);
        }
      } finally {
        btn.disabled = false;
        btn.textContent = "立即检查更新";
      }
    });
  }

  if ($("btnOpenUpdateUrl")) {
    $("btnOpenUpdateUrl").addEventListener("click", () => {
      if (supportHub.lastDownloadUrl) {
        window.pywebview.api.open_external_url(supportHub.lastDownloadUrl);
      }
    });
  }
}

window.addEventListener("pywebviewready", initApp);
if (window.pywebview && window.pywebview.api) {
  initApp();
}
