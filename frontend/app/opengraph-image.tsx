import { ImageResponse } from "next/og";
export const size = { width: 1200, height: 630 };
export default function Card() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        background: "#f8f7f2",
        color: "#21664e",
        fontSize: 100,
      }}
    >
      Whenly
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
