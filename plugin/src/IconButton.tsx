import React from "react";
import { DialogButton } from "@decky/ui";

/**
 * 与 DeckyClash 完全一致的图标按钮：
 * DialogButton + aspectRatio 1/1 + minWidth auto，宽度由图标撑开、高度与同一行的
 * Dropdown 对齐，焦点样式由 Steam 原生按钮负责。
 */
export function IconButton({
  onClick,
  disabled,
  children,
  style,
}: {
  onClick?: (e?: MouseEvent) => void;
  disabled?: boolean;
  children: React.ReactNode;
  style?: React.CSSProperties;
}) {
  return (
    <DialogButton
      style={{
        ...style,
        aspectRatio: "1 / 1",
        padding: "10px 12px",
        width: "fit-content",
        minWidth: "auto",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        flexShrink: 0,
      }}
      onClick={(e: MouseEvent) => onClick?.(e)}
      disabled={disabled}
    >
      {children}
    </DialogButton>
  );
}

export function PencilIcon() {
  return (
    <svg width={18} height={18} viewBox="0 0 24 24" fill="currentColor">
      <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z" />
    </svg>
  );
}

export function CloseIcon() {
  return (
    <svg width={18} height={18} viewBox="0 0 24 24" fill="currentColor">
      <path d="M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z" />
    </svg>
  );
}

export function TrashIcon({ color }: { color?: string }) {
  return (
    <svg width={18} height={18} viewBox="0 0 24 24" fill={color || "currentColor"}>
      <path d="M6 19a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z" />
    </svg>
  );
}

export function MoreIcon() {
  return (
    <svg width={18} height={18} viewBox="0 0 24 24" fill="currentColor">
      <path d="M6 10c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm12 0c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm-6 0c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z" />
    </svg>
  );
}
