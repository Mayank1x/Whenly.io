export default function manifest() {
  return {
    name: "Whenly · Daily history puzzle",
    short_name: "Whenly",
    start_url: "/",
    display: "standalone" as const,
    background_color: "#f8f7f2",
    theme_color: "#21664e",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
