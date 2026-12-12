// Loads the files the build writes into apps/web/api-data (bundled with the functions via vercel.json
// includeFiles). Cached per function instance. API_DATA_DIR overrides the folder (tests, local server).
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { makeStore } from './plants.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const dir = () => process.env.API_DATA_DIR || path.join(HERE, '..', 'api-data');

let plants = null;
let sources = null;

export function loadPlants() {
  if (!plants) {
    const raw = readFileSync(path.join(dir(), 'plants_v1.json.gz'));
    plants = makeStore(JSON.parse(gunzipSync(raw).toString('utf8')));
  }
  return plants;
}

export function loadSources() {
  if (!sources) sources = JSON.parse(readFileSync(path.join(dir(), 'sources.json'), 'utf8'));
  return sources;
}

export const deps = { plants: loadPlants, sources: loadSources };
