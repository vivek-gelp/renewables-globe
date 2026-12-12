// Vercel function: see apps/web/server/README.md. Routes in vercel.json.
import { deps } from '../server/data.js';
import { plantsHandler } from '../server/http.js';

export default plantsHandler(deps);
