import { ImageResponse } from "next/og";

export const runtime = "edge";
export const alt = "OXIW | دنیای فیلم و سریال";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        dir="rtl"
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: "76px",
          color: "#f7f4ed",
          background:
            "radial-gradient(circle at 15% 15%, rgba(212,175,55,.20), transparent 34%), radial-gradient(circle at 85% 85%, rgba(179,38,45,.28), transparent 38%), #111114",
          border: "12px solid #282226",
          fontFamily: "Arial, sans-serif"
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "18px",
            color: "#d4af37",
            fontSize: 34,
            fontWeight: 800,
            letterSpacing: 8
          }}
        >
          <div
            style={{
              width: 68,
              height: 68,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              border: "2px solid #d4af37",
              borderRadius: 18,
              fontSize: 34
            }}
          >
            O
          </div>
          OXIW
        </div>
        <div
          style={{
            display: "flex",
            marginTop: 54,
            fontSize: 76,
            fontWeight: 900,
            lineHeight: 1.3
          }}
        >
          دنیای فیلم و سریال
        </div>
        <div
          style={{
            display: "flex",
            marginTop: 24,
            color: "#c5beb4",
            fontSize: 32
          }}
        >
          جست‌وجو، کشف و انتخاب هوشمندانه‌تر
        </div>
        <div
          style={{
            display: "flex",
            marginTop: 58,
            color: "#d4af37",
            fontSize: 24,
            letterSpacing: 4
          }}
        >
          MOVIES · SERIES · DISCOVER
        </div>
      </div>
    ),
    { ...size }
  );
}
