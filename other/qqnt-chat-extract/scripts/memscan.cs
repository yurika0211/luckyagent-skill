using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class MemScan {
  [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint a, bool b, int pid);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr read);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  [DllImport("kernel32.dll")] static extern IntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MBI mbi, IntPtr len);
  [StructLayout(LayoutKind.Sequential)] public struct MBI { public IntPtr Base; public IntPtr AllocBase; public uint AllocProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }

  public static IntPtr Handle(int pid){ return OpenProcess(0x0410, false, pid); }
  public static void Close(IntPtr h){ CloseHandle(h); }

  public static byte[] Read(IntPtr h, long addr, int size){
    byte[] b = new byte[size];
    IntPtr got;
    if(!ReadProcessMemory(h, (IntPtr)addr, b, size, out got)) return null;
    if((long)got != size) return null;
    return b;
  }

  // returns absolute addresses of pattern hits
  public static List<long> Scan(IntPtr h, byte[] pat, out long scanned){
    var hits = new List<long>();
    scanned = 0;
    long addr = 0;
    var mbi = new MBI();
    while(true){
      if(VirtualQueryEx(h, (IntPtr)addr, out mbi, (IntPtr)Marshal.SizeOf(typeof(MBI))) == IntPtr.Zero) break;
      long baseA = (long)mbi.Base;
      long size = (long)mbi.RegionSize;
      if(size <= 0) break;
      bool usable = mbi.State == 0x1000 && (mbi.Protect & 0xFF) != 0x01 && (mbi.Protect & 0x100) == 0;
      if(usable && size <= 512L*1024*1024){
        const int CH = 4*1024*1024;
        for(long off=0; off<size; off+=CH){
          int want = (int)Math.Min(CH+pat.Length, size-off);
          if(want <= 0) break;
          byte[] buf = Read(h, baseA+off, want);
          if(buf == null) continue;
          scanned += buf.Length;
          for(int i=0; i<=buf.Length-pat.Length; i++){
            bool m = true;
            for(int j=0;j<pat.Length;j++){ if(buf[i+j]!=pat[j]){ m=false; break; } }
            if(m) hits.Add(baseA+off+i);
          }
        }
      }
      addr = baseA + size;
      if(addr < 0) break;
    }
    return hits;
  }
}