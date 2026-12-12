// Vercel function: see apps/web/server/README.md. Routes in vercel.json.
import { deps } from '../server/data.js';
import { sourcesHandler } from '../server/http.js';

export default sourcesHandler(deps);
