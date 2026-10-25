import React from "react";
import { definePlugin, staticClasses } from "@decky/ui";
import { App } from "./App";

function DecketIcon() {
  return (
    <svg width={22} height={22} viewBox="0 0 24 24" fill="currentColor">
      <path d="M4 7h11V4l5 4.5-5 4.5V10H4V7zm16 10H9v3l-5-4.5L9 11v3h11v3z" />
    </svg>
  );
}

export default definePlugin(() => {
  console.log("deck-easytier: frontend loaded");
  return {
    name: "Decky Easytier",
    titleView: <div className={staticClasses.Title}>Decky Easytier</div>,
    content: <App />,
    icon: <DecketIcon />,
    onDismount() {
      console.log("deck-easytier: panel unmounted");
    },
  };
});
