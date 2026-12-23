"use client";
import { useEffect, useState } from "react";
const sources = {
  rail: process.env.NEXT_PUBLIC_AD_RAIL_URL,
  banner: process.env.NEXT_PUBLIC_AD_BANNER_URL,
  box: process.env.NEXT_PUBLIC_AD_URL,
};
function consentGiven() {
  try {
    return localStorage.getItem("whenly-metrics") === "yes";
  } catch {
    return false;
  }
}
export function track(event: string) {
  if (process.env.NEXT_PUBLIC_ANALYTICS === "1" && consentGiven())
    void fetch("/api/v1/metrics", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Whenly": "1" },
      body: JSON.stringify({ event }),
      referrerPolicy: "no-referrer",
      credentials: "omit",
      keepalive: true,
    }).catch(() => {});
}
export function Consent() {
  const [consent, C] = useState(false);
  useEffect(() => C(consentGiven()), []);
  if (
    process.env.NEXT_PUBLIC_ANALYTICS !== "1" &&
    !Object.values(sources).some(Boolean)
  )
    return null;
  return (
    <label>
      <input
        type="checkbox"
        style={{ width: 20 }}
        checked={consent}
        onChange={(e) => {
          C(e.target.checked);
          localStorage.setItem(
            "whenly-metrics",
            e.target.checked ? "yes" : "no",
          );
        }}
      />{" "}
      Allow optional usage counts and sponsor content on this device
    </label>
  );
}
const sizes = { rail: [160, 600], banner: [728, 90], box: [300, 250] } as const;
export function Ad({
  placement = "box",
}: {
  placement?: "rail" | "below" | "box";
}) {
  const [slot, setSlot] = useState<keyof typeof sizes>();
  const [preview, setPreview] = useState(false);
  useEffect(() => {
    const preview =
      process.env.NEXT_PUBLIC_AD_PREVIEW === "1" ||
      (["localhost", "127.0.0.1"].includes(location.hostname) &&
        new URLSearchParams(location.search).get("adPreview") === "1");
    setPreview(preview);
    const wide = matchMedia("(min-width: 1232px)");
    const banner = matchMedia("(min-width: 780px)");
    function update() {
      if (!preview) {
        try {
          if (localStorage.getItem("whenly-metrics") !== "yes")
            return setSlot(undefined);
        } catch {
          return setSlot(undefined);
        }
      }
      if (placement === "rail")
        return setSlot(wide.matches ? "rail" : undefined);
      setSlot(
        placement === "below" && banner.matches && (sources.banner || preview)
          ? "banner"
          : "box",
      );
    }
    update();
    wide.addEventListener("change", update);
    banner.addEventListener("change", update);
    window.addEventListener("storage", update);
    return () => {
      wide.removeEventListener("change", update);
      banner.removeEventListener("change", update);
      window.removeEventListener("storage", update);
    };
  }, [placement]);
  if (!slot || (!preview && !sources[slot]?.startsWith("https://")))
    return null;
  const [width, height] = sizes[slot];
  return (
    <aside
      className={"ad ad-" + slot}
      aria-label={preview ? "Ad layout preview" : "Advertisement"}
      style={{ width }}
    >
      <small>{preview ? "Layout preview" : "Advertisement"}</small>
      {preview ? (
        <div style={{ height }}>
          {width} × {height}
        </div>
      ) : (
        <iframe
          width={width}
          height={height}
          title="Advertisement"
          sandbox="allow-scripts allow-popups"
          referrerPolicy="no-referrer"
          src={sources[slot]}
        />
      )}
    </aside>
  );
}
