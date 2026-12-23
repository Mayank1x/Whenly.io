export default function manifest() {
  return {
    name: "Whenly.fun · Daily history puzzle",
    short_name: "Whenly.fun",
    start_url: "/",
    display: "standalone" as const,
    background_color: "#ffffff",
    theme_color: "#ffffff",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
