// Local stand-in for the Vercel routes in vercel.json, for development and the CI end-to-end check.
// Usage: API_DATA_DIR=api-data node scripts/api-server.mjs [port]
import http from 'node:http';
import { deps } from '../server/data.js';
import { clientErrorHandler, mcpHandler, plantsHandler, sourcesHandler } from '../server/http.js';

const routes = [[/^\/v1\/plants(\/|$|\?)/, plantsHandler(deps)], [/^\/v1\/sources(\/?$|\?)/, sourcesHandler(deps)],
  [/^\/mcp\/?($|\?)/, mcpHandler(deps)], [/^\/api\/client-error\/?$/, clientErrorHandler()]];
const port = Number(process.argv[2] || 8787);
http.createServer((req, res) => {
  const r = routes.find(([re]) => re.test(req.url));
  if (r) return r[1](req, res);
  res.statusCode = 404;
  res.end('not found');
}).listen(port, () => console.log(`API on http://localhost:${port} (/v1/plants, /v1/sources, /mcp)`));
