package main

import (
	"bufio"
	"crypto/hmac"
	"crypto/sha1"
	"crypto/sha512"
	"encoding/binary"
	"fmt"
	"os"
	"runtime"
	"sync"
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
	if keyLen < len(out) {
		return out[:keyLen]
	}
	return out
}

func hmacFile(path string) (salt, ct, iv, stored []byte, err error) {
	f, e := os.Open(path)
	if e != nil {
		return nil, nil, nil, nil, e
	}
	defer f.Close()
	head := make([]byte, 0x400+4096)
	if _, e = f.Read(head); e != nil {
		return nil, nil, nil, nil, e
	}
	salt = head[0x400:0x410]
	page := head[0x400:]
	ct = page[16 : 4096-48]
	iv = page[4096-48 : 4096-32]
	stored = page[4096-32 : 4096-12]
	return
}

func main() {
	target := os.Args[1]
	salt, ct, iv, stored, err := hmacFile(target)
	if err != nil {
		panic(err)
	}
	msg := make([]byte, 0, len(ct)+20)
	msg = append(msg, ct...)
	msg = append(msg, iv...)
	msg = append(msg, 1, 0, 0, 0)
	_ = binary.LittleEndian

	cands := make(map[string]struct{}, 1<<22)
	for _, p := range os.Args[2:] {
		f, e := os.Open(p)
		if e != nil {
			fmt.Println("skip", p)
			continue
		}
		sc := bufio.NewScanner(f)
		sc.Buffer(make([]byte, 1<<20), 1<<20)
		for sc.Scan() {
			b := sc.Bytes()
			for i := 0; i+16 <= len(b); i++ {
				cands[string(b[i:i+16])] = struct{}{}
			}
		}
		f.Close()
	}
	fmt.Println("candidates:", len(cands))
	list := make([]string, 0, len(cands))
	for k := range cands {
		list = append(list, k)
	}
	cands = nil

	h := func(pw []byte) bool {
		k := pbkdf2(pw, salt, 4000, 32)
		hsalt := make([]byte, 16)
		for i := range salt {
			hsalt[i] = salt[i] ^ 0x3a
		}
		hk := pbkdf2(k, hsalt, 2, 32)
		m := hmac.New(sha1.New, hk)
		m.Write(msg)
		return hmac.Equal(m.Sum(nil), stored)
	}

	var wg sync.WaitGroup
	ch := make(chan string, 4096)
	var once sync.Once
	for w := 0; w < runtime.NumCPU(); w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for c := range ch {
				if h([]byte(c)) {
					once.Do(func() { fmt.Println("HIT:", c) })
					os.Exit(0)
				}
			}
		}()
	}
	for _, c := range list {
		ch <- c
	}
	close(ch)
	wg.Wait()
	fmt.Println("no hit")
}
