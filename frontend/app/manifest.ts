export default function manifest() {
  return {
    name: "Whenly · Daily history puzzle",
    short_name: "Whenly",
    start_url: "/",
    display: "standalone" as const,
    background_color: "#ffffff",
    theme_color: "#ffffff",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
