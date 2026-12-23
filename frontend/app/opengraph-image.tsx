import { ImageResponse } from "next/og";
import { readFileSync } from "node:fs";
import { join } from "node:path";
export const size = { width: 1200, height: 630 };
export default function Card() {
  const icon = readFileSync(join(process.cwd(), "public", "icon.svg")).toString(
    "base64",
  );
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        background: "#ffffff",
        color: "#21664e",
        fontSize: 100,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          fontWeight: 700,
          letterSpacing: "-4px",
        }}
      >
        <img
          src={"data:image/svg+xml;base64," + icon}
          width={108}
          height={108}
          alt=""
          style={{ marginRight: 20, transform: "rotate(-6deg)" }}
        />
        Whenly
        <span
          style={{
            color: "#b44d23",
            fontSize: 80,
            fontStyle: "italic",
            marginTop: 18,
          }}
        >
          .fun
        </span>
      </div>
      <div
        style={{
          display: "flex",
          margin: "30px",
          borderRadius: 10,
          background: "#1c211f",
          color: "#f8f7f2",
          padding: "12px 46px",
        }}
      >
        ? ? ? ?
      </div>
      <div style={{ fontSize: 42 }}>You know what happened. But when?</div>
    </div>,
    size,
  );
}
