package main

import (
	"bufio"
	"crypto/aes"
	"crypto/cipher"
	"crypto/hmac"
	"crypto/sha1"
	"crypto/sha512"
	"encoding/binary"
	"flag"
	"io"
	"fmt"
	"os"
)

func pbkdf2(pw, salt []byte, iter, keyLen int) []byte {
	prf := hmac.New(sha512.New, pw)
	prf.Write(salt)
	prf.Write([]byte{0, 0, 0, 1})
	u := prf.Sum(nil)
	out := make([]byte, len(u))
	copy(out, u)
	for i := 1; i < iter; i++ {
		prf.Reset()
		prf.Write(u)
		u = prf.Sum(u[:0])
		for j := range out {
			out[j] ^= u[j]
		}
	}
	return out[:keyLen]
}

func main() {
	in := flag.String("in", "", "")
	out := flag.String("out", "", "")
	key := flag.String("key", "", "")
	flag.Parse()
	f, err := os.Open(*in)
	if err != nil {
		panic(err)
	}
	defer f.Close()
	st, _ := f.Stat()
	size := st.Size()
	const PG = 4096
	rd := bufio.NewReaderSize(f, 1<<20)
	hdr := make([]byte, 0x400+PG)
	n, _ := rd.Read(hdr)
	if n < 0x400+PG {
		panic("short")
	}
	salt := hdr[0x400:0x410]
	k := pbkdf2([]byte(*key), salt, 4000, 32)
	hs := make([]byte, 16)
	for i := range salt {
		hs[i] = salt[i] ^ 0x3a
	}
	hk := pbkdf2(k, hs, 2, 32)
	blk, _ := aes.NewCipher(k)
	o, err := os.Create(*out)
	if err != nil {
		panic(err)
	}
	defer o.Close()
	w := bufio.NewWriterSize(o, 1<<20)
	defer w.Flush()
	npages := int((size - 0x400) / PG)
	buf := make([]byte, PG)
	pl := make([]byte, PG)
	// first page from hdr
	bad := 0
	for i := 0; i < npages; i++ {
		if i == 0 {
			copy(buf, hdr[0x400:])
		} else if _, err := io.ReadFull(rd, buf); err != nil {
			break
		}
		start := 0
		if i == 0 {
			start = 16
		}
		ct := buf[start : PG-48]
		iv := buf[PG-48 : PG-32]
		mac := buf[PG-32 : PG-12]
		m := hmac.New(sha1.New, hk)
		m.Write(ct)
		m.Write(iv)
		var pn [4]byte
		binary.LittleEndian.PutUint32(pn[:], uint32(i+1))
		m.Write(pn[:])
		if !hmac.Equal(m.Sum(nil), mac) {
			bad++
			fmt.Fprintf(os.Stderr, "badHMAC page=%d\n", i+1)
		}
		mode := cipher.NewCBCDecrypter(blk, iv)
		copy(pl, buf)
		mode.CryptBlocks(pl[start:PG-48], ct)
		for j := PG - 48; j < PG; j++ {
			pl[j] = 0
		}
		if i == 0 {
			copy(pl[0:16], []byte("SQLite format 3\x00"))
		}
		w.Write(pl[:PG])
	}
	fmt.Fprintf(os.Stderr, "pages=%d bad=%d\n", npages, bad)
	w.Flush()
	o.Sync()
}
