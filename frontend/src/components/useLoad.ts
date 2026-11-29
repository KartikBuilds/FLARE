import { useEffect, useState } from "react";

export type Load<T> = { state: "loading" } | { state: "ready"; data: T } | { state: "error"; error: unknown };

export function useLoad<T>(fn: () => Promise<T>, key: string): Load<T> {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  useEffect(() => {
    let live = true;
    setLoad({ state: "loading" });
    fn().then(
      (data) => live && setLoad({ state: "ready", data }),
      (error) => live && setLoad({ state: "error", error }),
    );
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return load;
}
