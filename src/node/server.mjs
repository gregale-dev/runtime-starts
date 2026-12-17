import { createServer } from 'node:http'
const stamp = Date.now().toString()
const server = createServer((req, res) => {
  const ok = req.method === 'GET' && ['/sample', '/healthz'].includes(req.url)
  res.writeHead(ok ? 200 : 404, {
    'Content-Type': 'text/plain',
    'Cache-Control': 'no-store',
    'X-Started': stamp,
    'Connection': 'close'
  })
  res.end(ok ? 'harbor\n' : 'missing\n')
})
server.listen(Number(process.env.PORT ?? 8080), process.env.HOST ?? '0.0.0.0',
  () => console.log(server.address().port))
