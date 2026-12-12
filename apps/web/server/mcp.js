// MCP server (Streamable HTTP, JSON responses only, no sessions) with tools get_plant, find_plants and
// find_sources. Same arguments and responses as the HTTP API. Pure: handleRpc(message, deps) -> reply|null.
import { BadRequest, findPlants, getPlant, plantResponse, MAX_LIMIT, MAX_RADIUS_KM } from './plants.js';
import { findSources } from './sources.js';

export const SUPPORTED_VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26'];
export const SERVER_INFO = { name: 'renewables-globe', title: 'Renewables globe: plants and data sources', version: '1.0.0' };

const str = (description) => ({ type: 'string', description });
export const TOOLS = [
  {
    name: 'get_plant',
    title: 'Get one renewable plant',
    description: 'One plant by plant_id (plants/v1). Returns the record with its source_id and as_of date, or an error if not found.',
    inputSchema: { type: 'object', properties: { plant_id: str('e.g. pl_3f2a9c1b7d4e') }, required: ['plant_id'], additionalProperties: false },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'find_plants',
    title: 'Find renewable plants',
    description: 'Operating renewable plants worldwide (plants/v1, from Global Energy Monitor GIPT, CC BY 4.0) matching all given filters. '
      + 'With near and radius_km, nearest first with distance_km. Page with next_cursor.',
    inputSchema: {
      type: 'object',
      properties: {
        country_code: str('ISO 3166-1 alpha-3, e.g. IND'),
        state_code: str('ISO 3166-2, e.g. IN-RJ (Indian states only so far)'),
        technology: { type: 'string', enum: ['solar', 'wind', 'hydro', 'storage', 'geothermal', 'biomass', 'other'] },
        near: str('lat,lon, e.g. 27.54,71.91; needs radius_km'),
        radius_km: { type: 'number', exclusiveMinimum: 0, maximum: MAX_RADIUS_KM },
        limit: { type: 'integer', minimum: 1, maximum: MAX_LIMIT, default: 100 },
        cursor: str('next_cursor from the previous page'),
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'find_sources',
    title: 'Find energy data sources',
    description: 'Websites and APIs that publish grid, plant, generation, demand, market and weather data, per country (sources/v1). '
      + 'licence_status to_confirm means do not build a paid feature on it yet. Leads are unchecked links.',
    inputSchema: {
      type: 'object',
      properties: {
        country: str('ISO 3166-1 alpha-3; global (*) sources are included'),
        kind: str('e.g. grid, plants, generation, demand, market, weather, capacity, queue'),
        product: str('globe, forecast, ledger, ...: sources a product uses'),
        subdivision: str('ISO 3166-2, e.g. IN-RJ'),
        include_leads: { type: 'boolean', default: false },
      },
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
];

const ok = (id, result) => ({ jsonrpc: '2.0', id, result });
const fail = (id, code, message) => ({ jsonrpc: '2.0', id: id ?? null, error: { code, message } });
const toolResult = (data) => ({ content: [{ type: 'text', text: JSON.stringify(data) }], structuredContent: data, isError: false });
const toolError = (message) => ({ content: [{ type: 'text', text: message }], isError: true });

function callTool(name, args, deps) {
  try {
    if (name === 'get_plant') {
      const store = deps.plants();
      const p = getPlant(store, args?.plant_id);
      return p ? toolResult(plantResponse(store, p)) : toolError(`no plant with plant_id ${args?.plant_id}`);
    }
    if (name === 'find_plants') return toolResult(findPlants(deps.plants(), args));
    if (name === 'find_sources') return toolResult(findSources(deps.sources(), args));
  } catch (e) {
    if (e instanceof BadRequest) return toolError(e.message);
    throw e;
  }
  return null;
}

/** One JSON-RPC message -> reply object, or null for a notification (HTTP 202, no body). */
export function handleRpc(msg, deps) {
  if (!msg || typeof msg !== 'object' || Array.isArray(msg) || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') {
    return fail(msg?.id, -32600, 'Invalid Request: send one JSON-RPC 2.0 object');
  }
  const { id, method, params } = msg;
  if (id === undefined) return null; // notifications (e.g. notifications/initialized) need no reply
  switch (method) {
    case 'initialize': {
      const asked = params?.protocolVersion;
      return ok(id, {
        protocolVersion: SUPPORTED_VERSIONS.includes(asked) ? asked : SUPPORTED_VERSIONS[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER_INFO,
        instructions: 'Read-only renewable plant records (plants/v1) and the energy data source register (sources/v1). '
          + 'Every plant carries source_id and as_of; show both. Hidden countries (RUS) are never returned.',
      });
    }
    case 'ping':
      return ok(id, {});
    case 'tools/list':
      return ok(id, { tools: TOOLS });
    case 'tools/call': {
      const res = callTool(params?.name, params?.arguments ?? {}, deps);
      return res ? ok(id, res) : fail(id, -32602, `unknown tool ${params?.name}`);
    }
    default:
      return fail(id, -32601, `method not found: ${method}`);
  }
}
