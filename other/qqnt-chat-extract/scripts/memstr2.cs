using System;
using System.IO;
using System.Runtime.InteropServices;
public class MemStr2 {
  [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint a, bool b, int pid);
  [DllImport("kernel32.dll", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr read);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  [DllImport("kernel32.dll")] static extern IntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MBI mbi, IntPtr len);
  [StructLayout(LayoutKind.Sequential)] public struct MBI { public IntPtr Base; public IntPtr AllocBase; public uint AllocProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }
  public static void Dump(int pid, string path){
    IntPtr h = OpenProcess(0x0410, false, pid);
    if(h == IntPtr.Zero) return;
    var sw = new StreamWriter(path, false);
    long addr = 0; var mbi = new MBI();
    while(true){
      if(VirtualQueryEx(h, (IntPtr)addr, out mbi, (IntPtr)Marshal.SizeOf(typeof(MBI))) == IntPtr.Zero) break;
      long baseA=(long)mbi.Base, size=(long)mbi.RegionSize;
      if(size<=0) break;
      bool ok = mbi.State==0x1000 && (mbi.Protect & 0xFF)!=0x01 && (mbi.Protect & 0x100)==0;
      if(ok && size <= 512L*1024*1024){
        int CH=8*1024*1024;
        for(long off=0; off<size; off+=CH){
          int want=(int)Math.Min(CH,size-off);
          if(want<=0) break;
          byte[] b=new byte[want]; IntPtr got;
          if(!ReadProcessMemory(h,(IntPtr)(baseA+off),b,want,out got)) continue;
          int i=0;
          while(i<want){
            int s=i; while(i<want && b[i]>=0x20 && b[i]<0x7f) i++;
            int len=i-s;
            if(len>=16 && len<=16) sw.WriteLine("A" + System.Text.Encoding.ASCII.GetString(b,s,len));
            if(len==0) i++;
          }
          // wide strings: printable ascii followed by 0x00
          i=0;
          while(i+1<want){
            int s=i; int cnt=0;
            while(i+1<want && b[i]>=0x20 && b[i]<0x7f && b[i+1]==0) { i+=2; cnt++; }
            if(cnt==16) sw.WriteLine("W" + System.Text.Encoding.ASCII.GetString(b,s,32).Replace("\0",""));
            if(cnt==0) i++;
          }
        }
      }
      addr=baseA+size; if(addr<0) break;
    }
    sw.Close(); CloseHandle(h);
  }
}
