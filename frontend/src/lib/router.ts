import { useEffect, useState } from "react";

export type Route =
  | { page: "scan" }
  | { page: "result"; id: string }
  | { page: "recommendations" }
  | { page: "benchmark" }
  | { page: "about" }
  | { page: "missing" };

export function parse(hash: string): Route {
  const path = hash.replace(/^#/, "") || "/";
  if (path === "/") return { page: "scan" };
  const result = path.match(/^\/results\/([^/]+)$/);
  if (result) return { page: "result", id: decodeURIComponent(result[1]) };
  if (path === "/recommendations") return { page: "recommendations" };
  if (path === "/benchmark") return { page: "benchmark" };
  if (path === "/about") return { page: "about" };
  return { page: "missing" };
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parse(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export function go(path: string) {
  window.location.hash = path;
}
