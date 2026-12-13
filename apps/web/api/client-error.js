// Vercel function: browser error reports, see apps/web/server/clientError.js.
import { clientErrorHandler } from '../server/http.js';

export default clientErrorHandler();
