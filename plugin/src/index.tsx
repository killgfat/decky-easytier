import React from "react";
import { definePlugin, staticClasses } from "@decky/ui";
import { App } from "./App";
import iconUrl from "./assets/easytier-icon.png";

// 图标来自 EasyTier 官方仓库（easytier-gui/src-tauri/icons/128x128.png）
function DecketIcon() {
  return (
    <img
      src={iconUrl}
      width={22}
      height={22}
      alt=""
      style={{ display: "block", borderRadius: 4 }}
    />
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
