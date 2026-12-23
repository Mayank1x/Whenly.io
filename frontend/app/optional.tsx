"use client";
import { useEffect, useState } from "react";
export function track(event: string) {
  if (
    process.env.NEXT_PUBLIC_ANALYTICS === "1" &&
    localStorage.getItem("whenly-metrics") === "yes"
  )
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
  useEffect(() => C(localStorage.getItem("whenly-metrics") === "yes"), []);
  if (
    process.env.NEXT_PUBLIC_ANALYTICS !== "1" &&
    !process.env.NEXT_PUBLIC_AD_URL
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
export function Ad() {
  const [yes, Y] = useState(false);
  useEffect(() => Y(localStorage.getItem("whenly-metrics") === "yes"), []);
  const url = process.env.NEXT_PUBLIC_AD_URL;
  return url?.startsWith("https://") && yes ? (
    <aside className="text-center mt-8" style={{ height: 280 }}>
      <small>Advertisement</small>
      <iframe
        title="Advertisement"
        width={300}
        height={250}
        className="mx-auto max-w-full"
        sandbox="allow-scripts allow-popups"
        referrerPolicy="no-referrer"
        src={url}
      />
    </aside>
  ) : null;
}
