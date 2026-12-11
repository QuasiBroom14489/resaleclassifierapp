// The site is served under a base path (zanenaz.com/resale, or /resaleclassifierapp on GitHub Pages). Every internal URL goes through here.
const BASE = import.meta.env.BASE_URL.replace(/\/$/, "");
export const url = (path: string) => `${BASE}${path.startsWith("/") ? path : `/${path}`}`;
export const home = () => BASE || "/";
