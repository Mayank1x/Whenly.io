import { routes, base } from "./site";
export default function sitemap() {
  return routes.map((path) => ({ url: base + "/" + path }));
}
