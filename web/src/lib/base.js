// Where the game data (data/, icons/, objects/, models/, ui/, maps/) is served from: same origin by
// default, or VITE_DATA_URL (e.g. a bucket) when the app and the data are hosted separately
const u = import.meta.env.VITE_DATA_URL || '';
export const D = u && !u.endsWith('/') ? u + '/' : u;
