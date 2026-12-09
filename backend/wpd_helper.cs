using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

namespace TredWpdPtp
{
    [StructLayout(LayoutKind.Sequential)]
    public struct PROPERTYKEY
    {
        public Guid fmtid;
        public uint pid;
        public PROPERTYKEY(string g, uint i) { fmtid = new Guid(g); pid = i; }
    }

    [StructLayout(LayoutKind.Explicit, Size = 24)]
    public struct PROPVARIANT
    {
        [FieldOffset(0)] public ushort vt;
        [FieldOffset(8)] public uint ulVal;
        [FieldOffset(8)] public ulong uhVal;
        [FieldOffset(8)] public IntPtr ptrVal;
    }

    [ComImport, Guid("a1567595-4c2f-4574-a6fa-ecef917b9a40"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPortableDeviceManager
    {
        int GetDevices([In, Out, MarshalAs(UnmanagedType.LPArray, ArraySubType = UnmanagedType.LPWStr)] string[] ids, ref uint c);
        int RefreshDeviceList();
        int GetDeviceFriendlyName([MarshalAs(UnmanagedType.LPWStr)] string id, [Out, MarshalAs(UnmanagedType.LPArray)] char[] buf, ref uint c);
    }

    [ComImport, Guid("625e2df8-6392-4cf0-9ad1-3cfa5f17775c"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPortableDevice
    {
        int Open([MarshalAs(UnmanagedType.LPWStr)] string id, IPortableDeviceValues ci);
        int SendCommand(uint f, IPortableDeviceValues p, out IPortableDeviceValues r);
        int Content(out IntPtr c);
        int Capabilities(out IntPtr cap);
        int Cancel();
        int Close();
    }

    [ComImport, Guid("6848f6f2-3155-4f86-b6f5-263eeeab3143"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPortableDeviceValues
    {
        int GetCount(ref uint c);
        int GetAt(uint i, ref PROPERTYKEY k, ref PROPVARIANT v);
        int SetValue(ref PROPERTYKEY k, ref PROPVARIANT v);
        int GetValue(ref PROPERTYKEY k, out PROPVARIANT v);
        int SetStringValue(ref PROPERTYKEY k, [MarshalAs(UnmanagedType.LPWStr)] string v);
        int GetStringValue(ref PROPERTYKEY k, [MarshalAs(UnmanagedType.LPWStr)] out string v);
        int SetUnsignedIntegerValue(ref PROPERTYKEY k, uint v);
        int GetUnsignedIntegerValue(ref PROPERTYKEY k, out uint v);
        int SetSignedIntegerValue(ref PROPERTYKEY k, int v);
        int GetSignedIntegerValue(ref PROPERTYKEY k, out int v);
        int SetUnsignedLargeIntegerValue(ref PROPERTYKEY k, ulong v);
        int GetUnsignedLargeIntegerValue(ref PROPERTYKEY k, out ulong v);
        int SetSignedLargeIntegerValue(ref PROPERTYKEY k, long v);
        int GetSignedLargeIntegerValue(ref PROPERTYKEY k, out long v);
        int SetFloatValue(ref PROPERTYKEY k, float v);
        int GetFloatValue(ref PROPERTYKEY k, out float v);
        int SetErrorValue(ref PROPERTYKEY k, int v);
        int GetErrorValue(ref PROPERTYKEY k, out int v);
        int SetKeyValue(ref PROPERTYKEY k, ref PROPERTYKEY v);
        int GetKeyValue(ref PROPERTYKEY k, out PROPERTYKEY v);
        int SetBoolValue(ref PROPERTYKEY k, int v);
        int GetBoolValue(ref PROPERTYKEY k, out int v);
        int SetIUnknownValue(ref PROPERTYKEY k, [MarshalAs(UnmanagedType.IUnknown)] object v);
        int GetIUnknownValue(ref PROPERTYKEY k, [MarshalAs(UnmanagedType.IUnknown)] out object v);
        int SetGuidValue(ref PROPERTYKEY k, ref Guid v);
        int GetGuidValue(ref PROPERTYKEY k, out Guid v);
        // IMPORTANT: Use raw IntPtr (never bare byte[]) to avoid C# COM SafeArray marshaling bug!
        int SetBufferValue(ref PROPERTYKEY k, IntPtr v, uint cb);
        int GetBufferValue(ref PROPERTYKEY k, out IntPtr p, out uint cb);
        int SetIPortableDeviceValuesValue(ref PROPERTYKEY k, IPortableDeviceValues v);
        int GetIPortableDeviceValuesValue(ref PROPERTYKEY k, out IPortableDeviceValues v);
        int SetIPortableDevicePropVariantCollectionValue(ref PROPERTYKEY k, IPortableDevicePropVariantCollection v);
        int GetIPortableDevicePropVariantCollectionValue(ref PROPERTYKEY k, out IPortableDevicePropVariantCollection v);
    }

    [ComImport, Guid("89b2e422-4f1b-4316-bcef-a44afea83eb3"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPortableDevicePropVariantCollection
    {
        int GetCount(out uint c);
        int GetAt(uint i, out PROPVARIANT v);
        int Add(ref PROPVARIANT v);
        int GetType(out ushort t);
        int ChangeType(ushort t);
        int Clear();
        int RemoveAt(uint i);
    }

    class Program
    {
        static Guid WPD_CAT_MTP_EXT = new Guid("4d545058-1a2e-4106-a357-771e0819fc56");
        static PROPERTYKEY WPD_PROP_CMD_CAT = new PROPERTYKEY("F0422A9C-5DC8-4440-B5BD-5DF28835658A", 1001);
        static PROPERTYKEY WPD_PROP_CMD_ID = new PROPERTYKEY("F0422A9C-5DC8-4440-B5BD-5DF28835658A", 1002);
        static PROPERTYKEY WPD_CLIENT_NAME = new PROPERTYKEY("204D9F0C-2292-4080-9F42-40664E70F859", 2);
        static PROPERTYKEY WPD_CLIENT_MAJOR = new PROPERTYKEY("204D9F0C-2292-4080-9F42-40664E70F859", 3);
        static PROPERTYKEY MTP_OP_CODE = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1001);
        static PROPERTYKEY MTP_OP_PARAMS = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1002);
        static PROPERTYKEY MTP_RESP_CODE = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1003);
        static PROPERTYKEY MTP_XFER_CTX = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1006);
        static PROPERTYKEY MTP_TOTAL_SIZE = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1007);
        static PROPERTYKEY MTP_BYTES_TO_READ = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1008);
        static PROPERTYKEY MTP_BYTES_READ = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1009);
        static PROPERTYKEY MTP_BYTES_TO_WRITE = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1010);
        static PROPERTYKEY MTP_BYTES_WRITTEN = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1011);
        static PROPERTYKEY MTP_XFER_DATA = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1012);
        static PROPERTYKEY MTP_OPT_BUFSIZE = new PROPERTYKEY("4d545058-1a2e-4106-a357-771e0819fc56", 1013);

        static IPortableDeviceValues NewVals()
        {
            return (IPortableDeviceValues)Activator.CreateInstance(
                Type.GetTypeFromCLSID(new Guid("0c15d503-d017-47ce-9016-7b3f978721cc")));
        }

        static IPortableDevicePropVariantCollection NewCol(params uint[] vals)
        {
            var c = (IPortableDevicePropVariantCollection)Activator.CreateInstance(
                Type.GetTypeFromCLSID(new Guid("08a99e2f-6d6d-4b80-af5a-baf2bcbe4cb9")));
            foreach (var v in vals) { var pv = new PROPVARIANT { vt = 19, ulVal = v }; c.Add(ref pv); }
            return c;
        }

        static string JEsc(string s)
        {
            if (s == null) return "";
            var sb = new StringBuilder(s.Length + 8);
            foreach (char ch in s)
            {
                if (ch == '\\') sb.Append("\\\\");
                else if (ch == '"') sb.Append("\\\"");
                else if (ch == '\r') sb.Append("\\r");
                else if (ch == '\n') sb.Append("\\n");
                else if (ch == '\t') sb.Append("\\t");
                else if (ch < 32) sb.AppendFormat("\\u{0:x4}", (int)ch);
                else sb.Append(ch);
            }
            return sb.ToString();
        }

        static byte[] ReadOp(IPortableDevice dev, uint op, out uint resp, params uint[] args)
        {
            resp = 0;
            var p = NewVals();
            p.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
            p.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 13);
            p.SetUnsignedIntegerValue(ref MTP_OP_CODE, op);
            p.SetIPortableDevicePropVariantCollectionValue(ref MTP_OP_PARAMS, NewCol(args));
            IPortableDeviceValues res;
            if (dev.SendCommand(0, p, out res) != 0 || res == null) return null;
            string ctx; ulong tot = 0; uint opt = 4096;
            res.GetStringValue(ref MTP_XFER_CTX, out ctx);
            res.GetUnsignedLargeIntegerValue(ref MTP_TOTAL_SIZE, out tot);
            res.GetUnsignedIntegerValue(ref MTP_OPT_BUFSIZE, out opt);
            if (opt == 0) opt = 4096;
            var all = new List<byte>();
            while (!string.IsNullOrEmpty(ctx))
            {
                uint toRead = (tot != 0xFFFFFFFF && tot > (ulong)all.Count)
                    ? (uint)Math.Min((ulong)opt, tot - (ulong)all.Count) : opt;
                if (tot != 0xFFFFFFFF && (ulong)all.Count >= tot) break;
                var rp = NewVals();
                rp.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
                rp.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 15);
                rp.SetStringValue(ref MTP_XFER_CTX, ctx);
                rp.SetUnsignedIntegerValue(ref MTP_BYTES_TO_READ, toRead);
                IntPtr rtmp = Marshal.AllocHGlobal((int)toRead);
                rp.SetBufferValue(ref MTP_XFER_DATA, rtmp, toRead);
                Marshal.FreeHGlobal(rtmp);
                IPortableDeviceValues rres;
                if (dev.SendCommand(0, rp, out rres) != 0 || rres == null) break;
                uint got = 0; rres.GetUnsignedIntegerValue(ref MTP_BYTES_READ, out got);
                IntPtr ptr; uint cb;
                if (got > 0 && rres.GetBufferValue(ref MTP_XFER_DATA, out ptr, out cb) == 0)
                {
                    uint take = Math.Min(got, cb);
                    byte[] buf = new byte[take];
                    Marshal.Copy(ptr, buf, 0, (int)take);
                    Marshal.FreeCoTaskMem(ptr);
                    all.AddRange(buf);
                }
                if (got < toRead || got == 0) break;
            }
            if (!string.IsNullOrEmpty(ctx))
            {
                var ep = NewVals();
                ep.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
                ep.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 17);
                ep.SetStringValue(ref MTP_XFER_CTX, ctx);
                IPortableDeviceValues eres; dev.SendCommand(0, ep, out eres);
                if (eres != null) eres.GetUnsignedIntegerValue(ref MTP_RESP_CODE, out resp);
            }
            return all.ToArray();
        }

        static uint WriteOp(IPortableDevice dev, uint op, byte[] payload, params uint[] args)
        {
            var p = NewVals();
            p.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
            p.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 14);
            p.SetUnsignedIntegerValue(ref MTP_OP_CODE, op);
            p.SetIPortableDevicePropVariantCollectionValue(ref MTP_OP_PARAMS, NewCol(args));
            p.SetUnsignedLargeIntegerValue(ref MTP_TOTAL_SIZE, (ulong)payload.Length);
            IPortableDeviceValues res;
            if (dev.SendCommand(0, p, out res) != 0 || res == null) return 0;
            string ctx; uint opt = 262144;
            res.GetStringValue(ref MTP_XFER_CTX, out ctx);
            res.GetUnsignedIntegerValue(ref MTP_OPT_BUFSIZE, out opt);
            if (opt == 0) opt = 262144;

            int off = 0;
            while (off < payload.Length)
            {
                int chunkLen = (int)Math.Min((long)opt, (long)(payload.Length - off));
                var wp = NewVals();
                wp.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
                wp.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 16);
                wp.SetStringValue(ref MTP_XFER_CTX, ctx);
                wp.SetUnsignedIntegerValue(ref MTP_BYTES_TO_WRITE, (uint)chunkLen);
                IntPtr wptr = Marshal.AllocHGlobal(chunkLen);
                Marshal.Copy(payload, off, wptr, chunkLen);
                wp.SetBufferValue(ref MTP_XFER_DATA, wptr, (uint)chunkLen);
                Marshal.FreeHGlobal(wptr);
                IPortableDeviceValues wres;
                if (dev.SendCommand(0, wp, out wres) != 0 || wres == null) return 0;
                uint written = 0; wres.GetUnsignedIntegerValue(ref MTP_BYTES_WRITTEN, out written);
                if (written == 0) return 0;
                off += (int)written;
            }

            var ep = NewVals();
            ep.SetGuidValue(ref WPD_PROP_CMD_CAT, ref WPD_CAT_MTP_EXT);
            ep.SetUnsignedIntegerValue(ref WPD_PROP_CMD_ID, 17);
            ep.SetStringValue(ref MTP_XFER_CTX, ctx);
            IPortableDeviceValues eres;
            dev.SendCommand(0, ep, out eres);
            uint resp = 0;
            if (eres != null) eres.GetUnsignedIntegerValue(ref MTP_RESP_CODE, out resp);
            return resp;
        }

        static string ReadPtpStr(byte[] d, ref int pos)
        {
            if (pos >= d.Length) return "";
            int len = d[pos++];
            if (len == 0 || pos + len * 2 > d.Length) return "";
            string s = Encoding.Unicode.GetString(d, pos, (len - 1) * 2);
            pos += len * 2;
            return s;
        }

        static ushort[] ReadU16Arr(byte[] d, ref int pos)
        {
            if (pos + 4 > d.Length) return new ushort[0];
            uint n = BitConverter.ToUInt32(d, pos); pos += 4;
            if (pos + n * 2 > d.Length) return new ushort[0];
            var a = new ushort[n];
            for (int i = 0; i < n; i++) { a[i] = BitConverter.ToUInt16(d, pos); pos += 2; }
            return a;
        }

        static bool FindCanonDevice(out string pnpId, out string friendlyName)
        {
            pnpId = null; friendlyName = "";
            var mgr = (IPortableDeviceManager)Activator.CreateInstance(
                Type.GetTypeFromCLSID(new Guid("0af10cec-2ecd-4b92-9581-34f6ae0637f3")));
            uint cnt = 0;
            mgr.GetDevices(null, ref cnt);
            if (cnt == 0) return false;
            string[] ids = new string[cnt];
            mgr.GetDevices(ids, ref cnt);
            for (int i = 0; i < cnt; i++)
            {
                if (ids[i] != null && ids[i].IndexOf("04a9", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    uint cch = 256; char[] buf = new char[cch];
                    mgr.GetDeviceFriendlyName(ids[i], buf, ref cch);
                    friendlyName = new string(buf, 0, (int)Math.Max(0, cch - 1));
                    pnpId = ids[i];
                    return true;
                }
            }
            return false;
        }

        static IPortableDevice OpenDevice(string pnpId, out int hr)
        {
            var dev = (IPortableDevice)Activator.CreateInstance(
                Type.GetTypeFromCLSID(new Guid("728a21c5-3d9e-48d7-9810-864848f0f404")));
            var ci = NewVals();
            ci.SetStringValue(ref WPD_CLIENT_NAME, "TRED MyCamera");
            ci.SetUnsignedIntegerValue(ref WPD_CLIENT_MAJOR, 2);
            hr = dev.Open(pnpId, ci);
            return hr == 0 ? dev : null;
        }

        [STAThread]
        static int Main(string[] args)
        {
            Console.OutputEncoding = Encoding.UTF8;
            string cmd = args.Length > 0 ? args[0].ToLowerInvariant() : "probe";
            string pnpId, friendly;
            if (!FindCanonDevice(out pnpId, out friendly))
            {
                Console.WriteLine("{\"ok\":true,\"connected\":false,\"error\":\"未检测到已连接的佳能 USB 相机\"}");
                return 0;
            }
            int openHr;
            var dev = OpenDevice(pnpId, out openHr);
            if (dev == null)
            {
                Console.WriteLine(string.Format(
                    "{{\"ok\":false,\"connected\":true,\"friendly\":\"{0}\",\"error\":\"无法打开相机 USB 会话 (0x{1:X8})，请关闭其它占用相机的软件后重试\"}}",
                    JEsc(friendly), openHr));
                return 0;
            }

            try
            {
                if (cmd == "probe")
                {
                    string dumpOut = args.Length > 1 ? args[1] : "";
                    uint rc;
                    string model = friendly, fw = "", serial = "";
                    bool has900E = false, has900F = false, has9010 = false, has9011 = false;
                    var info = ReadOp(dev, 0x1001, out rc);
                    if (rc == 0x2001 && info != null && info.Length > 20)
                    {
                        int pos = 8;
                        ReadPtpStr(info, ref pos);
                        pos += 2;
                        var ops = ReadU16Arr(info, ref pos);
                        ReadU16Arr(info, ref pos);
                        ReadU16Arr(info, ref pos);
                        ReadU16Arr(info, ref pos);
                        ReadU16Arr(info, ref pos);
                        ReadPtpStr(info, ref pos);
                        string m = ReadPtpStr(info, ref pos);
                        if (!string.IsNullOrEmpty(m)) model = m;
                        fw = ReadPtpStr(info, ref pos);
                        serial = ReadPtpStr(info, ref pos);
                        foreach (var op in ops)
                        {
                            if (op == 0x900E) has900E = true;
                            if (op == 0x900F) has900F = true;
                            if (op == 0x9010) has9010 = true;
                            if (op == 0x9011) has9011 = true;
                        }
                    }

                    bool supported = has900E && has900F && has9010 && has9011;
                    var sb = new StringBuilder();
                    sb.Append("{");
                    sb.Append("\"ok\":true,\"connected\":true");
                    sb.AppendFormat(",\"model\":\"{0}\"", JEsc(model));
                    sb.AppendFormat(",\"firmware\":\"{0}\"", JEsc(fw));
                    sb.AppendFormat(",\"serial\":\"{0}\"", JEsc(serial));
                    sb.AppendFormat(",\"pnp_id\":\"{0}\"", JEsc(pnpId));
                    sb.AppendFormat(",\"supports_custom_sound\":{0}", supported ? "true" : "false");

                    if (supported)
                    {
                        var spec = ReadOp(dev, 0x900E, out rc);
                        uint ver = 0, maxArea = 0, kinds = 0, customNum = 0, startNum = 2;
                        if (rc == 0x2001 && spec != null && spec.Length >= 20)
                        {
                            ver = BitConverter.ToUInt32(spec, 0);
                            maxArea = BitConverter.ToUInt32(spec, 4);
                            kinds = BitConverter.ToUInt32(spec, 8);
                            customNum = BitConverter.ToUInt32(spec, 12);
                            startNum = BitConverter.ToUInt32(spec, 16);
                        }
                        sb.AppendFormat(",\"spec\":{{\"ver\":{0},\"max_area\":{1},\"kinds\":{2},\"custom_num\":{3},\"start_num\":{4}}}",
                            ver, maxArea, kinds, customNum, startNum);

                        var itemInfo = ReadOp(dev, 0x900F, out rc);
                        sb.Append(",\"items_spec\":[");
                        if (rc == 0x2001 && itemInfo != null)
                        {
                            bool first = true;
                            for (int i = 0; i + 16 <= itemInfo.Length; i += 16)
                            {
                                if (!first) sb.Append(",");
                                first = false;
                                sb.AppendFormat("{{\"kind\":{0},\"max_size\":{1},\"max_msec\":{2},\"format_id\":{3}}}",
                                    BitConverter.ToUInt32(itemInfo, i),
                                    BitConverter.ToUInt32(itemInfo, i + 4),
                                    BitConverter.ToUInt32(itemInfo, i + 8),
                                    BitConverter.ToUInt32(itemInfo, i + 12));
                            }
                        }
                        sb.Append("]");

                        if (!string.IsNullOrEmpty(dumpOut) && startNum >= 1)
                        {
                            uint slotParam = startNum - 1;
                            var blob = ReadOp(dev, 0x9010, out rc, slotParam);
                            if (rc == 0x2001 && blob != null && blob.Length >= 42)
                            {
                                File.WriteAllBytes(dumpOut, blob);
                                sb.AppendFormat(",\"dumped_bytes\":{0},\"slot_param\":{1}", blob.Length, slotParam);
                            }
                            else
                            {
                                sb.AppendFormat(",\"dumped_bytes\":0,\"slot_param\":{0}", slotParam);
                            }
                        }
                    }
                    sb.Append("}");
                    Console.WriteLine(sb.ToString());
                    return 0;
                }
                else if (cmd == "write")
                {
                    if (args.Length < 3) { Console.WriteLine("{\"ok\":false,\"error\":\"missing args\"}"); return 1; }
                    uint slotParam = uint.Parse(args[1]);
                    string binPath = args[2];
                    string verifyDump = args.Length > 3 ? args[3] : "";
                    byte[] payload = File.ReadAllBytes(binPath);

                    uint wrc = WriteOp(dev, 0x9011, payload, slotParam);
                    if (wrc != 0x2001)
                    {
                        Console.WriteLine(string.Format("{{\"ok\":false,\"write_rc\":\"0x{0:X4}\",\"error\":\"相机拒绝写入 (0x{0:X4})，请检查文件格式与大小上限\"}}", wrc));
                        return 0;
                    }

                    uint rrc;
                    var verify = ReadOp(dev, 0x9010, out rrc, slotParam);
                    int vlen = (verify != null) ? verify.Length : 0;
                    int vcount = (verify != null && verify.Length >= 8) ? BitConverter.ToUInt16(verify, 6) : 0;
                    if (verify != null && verify.Length >= 42 && !string.IsNullOrEmpty(verifyDump))
                        File.WriteAllBytes(verifyDump, verify);

                    Console.WriteLine(string.Format(
                        "{{\"ok\":{0},\"write_rc\":\"0x{1:X4}\",\"verify_rc\":\"0x{2:X4}\",\"sent_bytes\":{3},\"verify_bytes\":{4},\"verify_items\":{5}}}",
                        (rrc == 0x2001 && vlen >= 42) ? "true" : "false", wrc, rrc, payload.Length, vlen, vcount));
                    return 0;
                }
                else
                {
                    Console.WriteLine("{\"ok\":false,\"error\":\"unknown command\"}");
                    return 1;
                }
            }
            finally
            {
                dev.Close();
            }
        }
    }
}
