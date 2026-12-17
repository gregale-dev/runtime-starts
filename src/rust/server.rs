use std::env;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn respond(mut socket: TcpStream, stamp: u128) -> io::Result<()> {
    socket.set_read_timeout(Some(Duration::from_secs(3)))?;
    let mut request = BufReader::new((&socket).take(16384));
    let mut line = String::new();
    request.read_line(&mut line)?;
    let ok = line.starts_with("GET /sample HTTP/") || line.starts_with("GET /healthz HTTP/");
    loop {
        line.clear();
        if request.read_line(&mut line)? == 0 {
            return Ok(());
        }
        if line == "\r\n" {
            break;
        }
    }
    let (status, body) = if ok {
        ("200 OK", "harbor\n")
    } else {
        ("404 Not Found", "missing\n")
    };
    write!(socket, "HTTP/1.1 {status}\r\nContent-Type: text/plain\r\nContent-Length: {}\r\nCache-Control: no-store\r\nX-Started: {stamp}\r\nConnection: close\r\n\r\n{body}",body.len())
}
fn main() -> io::Result<()> {
    let stamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let host = env::var("HOST").unwrap_or_else(|_| "0.0.0.0".into());
    let port = env::var("PORT").unwrap_or_else(|_| "8080".into());
    let listener = TcpListener::bind(format!("{host}:{port}"))?;
    println!("{}", listener.local_addr()?.port());
    io::stdout().flush()?;
    for socket in listener.incoming().flatten() {
        let _ = respond(socket, stamp);
    }
    Ok(())
}
