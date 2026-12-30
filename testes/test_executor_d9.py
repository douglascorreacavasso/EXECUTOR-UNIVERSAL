import os, unittest
from dataclasses import replace
from executor_universal.windows_native import NativeWindows,Info,read_verified,MAX_FILE,DIRECTORY,REPARSE
from executor_universal.core import platform_profile

class Double:
    """Double de API, não simula prova nativa Windows."""
    def __init__(self):
        self.root=Info(10,20,DIRECTORY,1,0,1,1)
        self.data=b"one\ntwo";self.file=Info(10,30,0,1,len(self.data),1,1)
        self.opened=[];self.closed=[];self.pos={};self.inspections=0
    def inspect(self,h):
        if h=="root":return self.root
        self.inspections+=1;return self.file
    def open_relative(self,root,name):
        assert root=="root"
        h=len(self.opened)+1;self.opened.append((h,name));self.pos[h]=0;return h
    def read(self,h,n):
        b=self.data[self.pos[h]:self.pos[h]+n];self.pos[h]+=len(b);return b
    def close(self,h):self.closed.append(h)

class D9(unittest.TestCase):
    def call(self,b,**kw):
        return read_verified("root",(10,20),"a.txt","files.text_stats",api=b,**kw)
    def test_double_two_observations(self):
        b=Double();r=self.call(b)
        self.assertEqual((r["lines"],r["words"],r["bytes"]),(2,2,7))
        self.assertEqual((b.opened,b.closed),([(1,"a.txt"),(2,"a.txt")],[1,2]))
    def test_root_identity_and_reparse_before_open(self):
        for root in [Info(10,21,DIRECTORY,1,0,1,1),Info(10,20,DIRECTORY|REPARSE,1,0,1,1)]:
            b=Double();b.root=root
            with self.assertRaises(ValueError):self.call(b)
            self.assertEqual(b.opened,[])
    def test_file_reparse_links_volume_size(self):
        for attrs in [dict(attrs=REPARSE),dict(links=2),dict(volume=11),dict(size=MAX_FILE+1)]:
            b=Double();b.file=replace(b.file,**attrs)
            with self.assertRaises(ValueError):self.call(b)
            self.assertEqual(b.closed,[1])
    def test_mutated_during_read_and_second_open(self):
        class Changed(Double):
            def inspect(self,h):
                r=super().inspect(h)
                return replace(r,modified=2) if h!="root" and self.inspections>1 else r
        b=Changed()
        with self.assertRaises(ValueError):self.call(b)
        self.assertEqual(b.closed,[1])
        class Replaced(Double):
            def inspect(self,h):
                r=super().inspect(h)
                return replace(r,index=31) if h==2 else r
        b=Replaced()
        with self.assertRaises(ValueError):self.call(b)
        self.assertEqual(b.closed,[1,2])
    def test_invalid_names_never_open(self):
        b=Double()
        for n in ["../x","NUL","x:stream","x."]:
            with self.assertRaises(ValueError):read_verified("root",(10,20),n,"files.stat",api=b)
        self.assertEqual(b.opened,[])
    def test_native_unavailable_and_catalog_not_promoted(self):
        if os.name!="nt":
            with self.assertRaises(RuntimeError):NativeWindows()
        else:
            self.assertFalse(platform_profile()["available"])
        self.assertNotEqual(platform_profile()["adapter"],"windows-readonly")
