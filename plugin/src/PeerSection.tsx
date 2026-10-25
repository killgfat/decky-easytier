import React from "react";
import { PanelSection, PanelSectionRow, Field, Focusable } from "@decky/ui";
import { toaster } from "@decky/api";
import { Peer } from "./api";

interface Props {
  peers: Peer[];
  running: boolean;
}

function latency(ms: number | null): string {
  return ms === null || ms === undefined ? "-" : ms + " ms";
}

async function copyText(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch (e) {
    /* 权限被拒时走 execCommand 兜底 */
  }
  try {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    area.setSelectionRange(0, text.length);
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    return ok;
  } catch (e) {
    return false;
  }
}

async function copyIp(ip: string) {
  const ok = await copyText(ip);
  try {
    toaster.toast({
      title: "Decky Easytier",
      body: ok ? "已复制 " + ip : "复制失败，IP 为 " + ip,
    });
  } catch (e) {
    /* 非 decky 环境 */
  }
}

export function PeerSection({ peers, running }: Props) {
  return (
    <PanelSection title={running ? "节点 · " + peers.length : "节点"}>
      {!running ? (
        <PanelSectionRow>
          <Field label="未连接" description="启动配置后这里会显示 peer 表" />
        </PanelSectionRow>
      ) : peers.length === 0 ? (
        <PanelSectionRow>
          <Field label="暂时没有其它节点" description="检查 Peer 服务器地址，或等待打洞完成" />
        </PanelSectionRow>
      ) : (
        peers.map((p) => (
          <PanelSectionRow key={p.ip + p.hostname}>
            <Focusable
              data-peer-row="1"
              focusClassName="decket-peer--focused"
              onActivate={() => copyIp(p.ip)}
              onClick={() => copyIp(p.ip)}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 8,
                padding: "6px 8px",
                borderRadius: 3,
              }}
            >
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {p.hostname}
              </span>
              <span style={{ flexShrink: 0, opacity: 0.8, fontSize: 12 }}>
                {p.ip} · {latency(p.latency_ms)} ·{" "}
                <span style={{ color: p.connection === "p2p" ? "#59bf40" : "#e0a03a" }}>
                  {p.connection === "p2p" ? "p2p" : "relay"}
                </span>
              </span>
            </Focusable>
          </PanelSectionRow>
        ))
      )}
    </PanelSection>
  );
}
