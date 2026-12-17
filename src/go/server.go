package main

import (
	"fmt"
	"net"
	"net/http"
	"os"
	"time"
)

func main() {
	stamp := fmt.Sprint(time.Now().UnixNano())
	host, port := os.Getenv("HOST"), os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	listener, err := net.Listen("tcp4", net.JoinHostPort(host, port))
	if err != nil {
		panic(err)
	}
	srv := &http.Server{ReadHeaderTimeout: 3 * time.Second, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "text/plain")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Started", stamp)
		w.Header().Set("Connection", "close")
		if r.Method != "GET" || (r.RequestURI != "/sample" && r.RequestURI != "/healthz") {
			http.Error(w, "missing", 404)
			return
		}
		fmt.Fprintln(w, "harbor")
	})}
	fmt.Println(listener.Addr().(*net.TCPAddr).Port)
	if err := srv.Serve(listener); err != nil {
		panic(err)
	}
}
