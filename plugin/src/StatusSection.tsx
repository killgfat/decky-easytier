import React, { useEffect, useState } from "react";
import {
  PanelSection,
  PanelSectionRow,
  Field,
  ToggleField,
  Dropdown,
  DialogButton,
  Focusable,
} from "@decky/ui";
import { CoreStatus, Profile } from "./api";
import { IconButton, PencilIcon } from "./IconButton";

interface Props {
  status: CoreStatus | null;
  profiles: Profile[];
  selectedId: string;
  busy: boolean;
  onSelect: (id: string) => void;
  onToggle: (running: boolean) => void;
  onAutostart: (enabled: boolean) => void;
  onWatchdog: (enabled: boolean) => void;
  onManage: () => void;
  onInstallCore: () => void;
}

function uptimeText(seconds: number): string {
  if (!seconds || seconds < 1) return "";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return m > 0 ? m + " 分 " + String(s).padStart(2, "0") + " 秒" : s + " 秒";
}

export function StatusSection(props: Props) {
  const { status, profiles, selectedId, busy } = props;
  const running = !!status?.running;
  const selected = profiles.find((p) => p.id === selectedId);
  const [autostartOn, setAutostartOn] = useState(false);
  const [watchdogOn, setWatchdogOn] = useState(false);

  useEffect(() => {
    setAutostartOn(!!selectedId && !!status && status.autostart_id === selectedId);
    setWatchdogOn(!!status?.watchdog_enabled);
  }, [selectedId, status?.autostart_id, status?.watchdog_enabled]);

  const dot = (
    <span
      style={{
        display: "inline-block",
        width: 8,
        height: 8,
        borderRadius: 4,
        marginRight: 6,
        background: running ? "#59bf40" : "#8b929a",
      }}
    />
  );

  const meta = running
    ? [
        status?.ipv4 ? "VPN IP " + status.ipv4 : "正在获取 IP",
        (status?.peer_count ?? 0) + " 个节点",
        status?.uptime_s ? "在线 " + uptimeText(status.uptime_s) : "",
      ]
        .filter(Boolean)
        .join(" · ")
    : status?.bin_available
      ? "选择配置后打开开关"
      : "未检测到 easytier-core";

  return (
    <PanelSection title="Decky Easytier">
      <PanelSectionRow>
        <Field
          label={
            <span>
              {dot}
              {running ? "运行中 · " + (status?.profile_name || "未命名") : "未运行"}
            </span>
          }
          description={meta}
        />
      </PanelSectionRow>

      <PanelSectionRow>
        <ToggleField
          label="连接"
          description={selected ? selected.name : "先选择一个配置"}
          checked={running}
          disabled={busy || (!running && !selectedId)}
          onChange={props.onToggle}
        />
      </PanelSectionRow>

      <PanelSectionRow>
        <Field
          label="配置"
          description={
            selected
              ? selected.name + " · " + (selected.dhcp ? "DHCP" : selected.ipv4 || "未填 IP")
              : "还没有配置，点右侧编辑新建"
          }
          childrenLayout="below"
          bottomSeparator="none"
        >
          <Focusable
            style={{ display: "flex", flexGrow: 1, columnGap: 10, width: "100%" }}
          >
            <div style={{ flex: 1, minWidth: 0 }}>
              <Dropdown
                rgOptions={profiles.map((p) => ({ label: p.name, data: p.id }))}
                selectedOption={selectedId}
                disabled={busy || profiles.length === 0}
                strDefaultLabel={profiles.length ? "选择配置" : "还没有配置"}
                onChange={(option) => props.onSelect(String(option.data))}
              />
            </div>
            <IconButton disabled={busy} onClick={props.onManage}>
              <PencilIcon />
            </IconButton>
          </Focusable>
        </Field>
      </PanelSectionRow>

      <PanelSectionRow>
        <ToggleField
          label="开机自动连接"
          description={selected ? selected.name : "先选择一个配置"}
          checked={autostartOn}
          disabled={busy || !selectedId}
          onChange={(value) => {
            setAutostartOn(value);
            props.onAutostart(value);
          }}
        />
      </PanelSectionRow>

      <PanelSectionRow>
        <ToggleField
          label="看门狗"
          description="core 意外退出时自动拉起"
          checked={watchdogOn}
          disabled={busy}
          onChange={(value) => {
            setWatchdogOn(value);
            props.onWatchdog(value);
          }}
        />
      </PanelSectionRow>

      {status && !status.bin_available ? (
        <PanelSectionRow>
          <Field
            label={
              status.bin_state === "downloading"
                ? "正在下载 EasyTier " + (status.bin_version || "v2.7.2")
                : "缺少 EasyTier core"
            }
            description={status.bin_state === "error" ? status.bin_error : "可自动下载，或安装离线包"}
            childrenLayout="below"
          >
            <DialogButton
              style={{ width: "100%" }}
              disabled={busy || status.bin_state === "downloading"}
              onClick={props.onInstallCore}
            >
              {status.bin_state === "error" ? "重试下载" : "下载 core"}
            </DialogButton>
          </Field>
        </PanelSectionRow>
      ) : null}

      {status && status.bin_available && status.bin_update_available ? (
        <PanelSectionRow>
          <Field
            label={
              status.bin_state === "downloading"
                ? "正在升级 EasyTier " + (status.bin_version || "v2.7.2")
                : "EasyTier 可升级到 " + (status.bin_version || "v2.7.2")
            }
            description={
              status.bin_state === "error"
                ? status.bin_error
                : "当前 " + (status.version || "未知") + "，重启后生效"
            }
            childrenLayout="below"
          >
            <DialogButton
              style={{ width: "100%" }}
              disabled={busy || status.bin_state === "downloading"}
              onClick={props.onInstallCore}
            >
              {status.bin_state === "error" ? "重试升级" : "升级 core"}
            </DialogButton>
          </Field>
        </PanelSectionRow>
      ) : null}

      {status?.last_error ? (
        <PanelSectionRow>
          <Field label={<span style={{ color: "#e0a03a" }}>{status.last_error}</span>} />
        </PanelSectionRow>
      ) : null}
    </PanelSection>
  );
}
