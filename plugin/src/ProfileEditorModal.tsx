import React, { useState } from "react";
import { ConfirmModal, TextField, ToggleField, ButtonItem } from "@decky/ui";
import { Profile, ProfileDraft, ProfileOptions } from "./api";
import { IconButton, CloseIcon } from "./IconButton";

const FLAG_OPTIONS: { key: string; label: string; description?: string }[] = [
  { key: "disable_p2p", label: "禁用 P2P", description: "只走中转，适合严格 NAT" },
  { key: "p2p_only", label: "仅 P2P", description: "不经过中转" },
  { key: "enable_exit_node", label: "作为出口节点", description: "允许其他设备经本机访问外网" },
  { key: "latency_first", label: "延迟优先" },
  { key: "multi_thread", label: "多线程" },
  { key: "no_tun", label: "不创建 TUN", description: "只做三层转发，不接管系统路由" },
  { key: "private_mode", label: "私有模式" },
  { key: "relay_all_peer_rpc", label: "转发所有 Peer RPC" },
  { key: "prefer_peer_relay", label: "优先对等中转", description: "优先使用已有对等节点中转" },
  { key: "enable_udp_fec", label: "UDP 前向纠错 (FEC)", description: "丢包链路补充修复包，两端都需支持" },
];

const LIST_FIELDS: { key: string; label: string; placeholder: string; hint?: string }[] = [
  { key: "proxy_cidrs", label: "子网代理", placeholder: "10.0.0.0/24, 192.168.1.0/24" },
  { key: "listener_urls", label: "监听器", placeholder: "tcp://0.0.0.0:11010, udp://0.0.0.0:11010" },
  { key: "exit_nodes", label: "出口节点", placeholder: "10.144.0.9" },
  { key: "relay_network_whitelist", label: "中转白名单", placeholder: "home-network, office" },
  { key: "routes", label: "手动路由", placeholder: "10.9.0.0/16" },
  { key: "mapped_listeners", label: "映射监听", placeholder: "tcp://0.0.0.0:12345" },
];

interface FormState {
  id: string;
  name: string;
  network_name: string;
  network_secret: string;
  hostname: string;
  ipv4: string;
  dhcp: boolean;
  socks5_port: string;
  mtu: string;
  flags: Record<string, boolean>;
  dev_name: string;
  recv_limit: string;
  lists: Record<string, string>;
}

function splitValues(text: string): string[] {
  return String(text || "")
    .split(/[\n,，;；]+/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function joinValues(values?: string[]): string {
  return (values || []).join(", ");
}

function toForm(profile?: Profile): FormState {
  const options: ProfileOptions = profile?.options || {};
  const flags: Record<string, boolean> = {};
  for (const flag of FLAG_OPTIONS) {
    flags[flag.key] = !!(options.flags && options.flags[flag.key]);
  }
  if (profile?.disable_p2p) flags.disable_p2p = true;
  if (profile?.enable_exit_node) flags.enable_exit_node = true;
  const lists: Record<string, string> = {};
  for (const field of LIST_FIELDS) {
    lists[field.key] = joinValues((options as Record<string, unknown>)[field.key] as string[]);
  }
  return {
    id: profile?.id || "",
    name: profile?.name || "",
    network_name: profile?.network_name || "",
    network_secret: "",
    hostname: profile?.hostname || "",
    ipv4: profile?.ipv4 || "",
    dhcp: !!profile?.dhcp,
    socks5_port:
      profile?.socks5_port === undefined || profile?.socks5_port === null || profile?.socks5_port === ""
        ? ""
        : String(profile.socks5_port),
    mtu:
      profile?.mtu === undefined || profile?.mtu === null || profile?.mtu === ""
        ? ""
        : String(profile.mtu),
    flags,
    dev_name: options.dev_name || "",
    recv_limit:
      options.instance_recv_bps_limit === undefined || options.instance_recv_bps_limit === ""
        ? ""
        : String(options.instance_recv_bps_limit),
    lists,
  };
}

function splitPeers(text: string): string[] {
  return String(text || "")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

export function ProfileEditorModal({
  profile,
  onSave,
  onDelete,
  closeModal,
}: {
  profile?: Profile;
  onSave: (payload: Partial<ProfileDraft>) => Promise<boolean>;
  onDelete?: () => Promise<void> | void;
  closeModal?: () => void;
}) {
  const [form, setForm] = useState<FormState>(() => toForm(profile));
  const [peers, setPeers] = useState<string[]>(() => {
    const list = splitPeers(profile?.location || "");
    return list.length ? list : [""];
  });
  const [showAdvanced, setShowAdvanced] = useState(false);

  const set = <K extends keyof FormState>(key: K, value: FormState[K]) =>
    setForm((prev) => ({ ...prev, [key]: value }));

  const setFlag = (key: string, value: boolean) =>
    setForm((prev) => ({ ...prev, flags: { ...prev.flags, [key]: value } }));

  const setList = (key: string, value: string) =>
    setForm((prev) => ({ ...prev, lists: { ...prev.lists, [key]: value } }));

  const canSave =
    !!form.name.trim() && !!form.network_name.trim() && (form.dhcp || !!form.ipv4.trim());

  const submit = async () => {
    const options: ProfileOptions = {
      flags: { ...form.flags },
      dev_name: form.dev_name.trim(),
      instance_recv_bps_limit: form.recv_limit === "" ? "" : Number(form.recv_limit),
    };
    for (const field of LIST_FIELDS) {
      (options as Record<string, unknown>)[field.key] = splitValues(form.lists[field.key] || "");
    }
    const payload: Partial<ProfileDraft> = {
      id: form.id,
      name: form.name.trim(),
      network_name: form.network_name.trim(),
      hostname: form.hostname.trim(),
      ipv4: form.ipv4.trim(),
      dhcp: form.dhcp,
      location: peers.map((p) => p.trim()).filter(Boolean).join("\n"),
      disable_p2p: !!form.flags.disable_p2p,
      enable_exit_node: !!form.flags.enable_exit_node,
      socks5_port: form.socks5_port === "" ? "" : Number(form.socks5_port),
      mtu: form.mtu === "" ? "" : Number(form.mtu),
      advanced: "",
      options,
    };
    if (form.network_secret) payload.network_secret = form.network_secret;
    const ok = await onSave(payload);
    if (ok) closeModal?.();
  };

  return (
    <ConfirmModal
      closeModal={closeModal}
      strTitle={profile?.id ? "编辑配置" : "新建配置"}
      strOKButtonText="保存"
      bOKDisabled={!canSave}
      onOK={submit}
      bAllowFullSize={false}
      onMiddleButton={
        onDelete
          ? async () => {
              closeModal?.();
              await onDelete();
            }
          : undefined
      }
      strMiddleButtonText={onDelete ? <span style={{ color: "#e05a4f" }}>删除</span> : undefined}
    >
      <div style={{ display: "flex", flexDirection: "column", gap: 12, width: "100%" }}>
        <TextField style={{ width: "100%" }} label="配置名称" value={form.name} onChange={(e) => set("name", e?.target.value ?? "")} />
        <TextField
          style={{ width: "100%" }}
          label="网络名称"
          value={form.network_name}
          onChange={(e) => set("network_name", e?.target.value ?? "")}
        />
        <TextField
          style={{ width: "100%" }}
          label="网络密码"
          value={form.network_secret}
          onChange={(e) => set("network_secret", e?.target.value ?? "")}
          description={profile?.has_secret ? "已保存密钥，留空表示不修改" : "无密钥网络可留空"}
        />
        <TextField
          style={{ width: "100%" }}
          label={form.dhcp ? "虚拟 IPv4（自动分配）" : "虚拟 IPv4"}
          value={form.dhcp ? "" : form.ipv4}
          disabled={form.dhcp}
          onChange={(e) => set("ipv4", e?.target.value ?? "")}
        />
        <ToggleField
          label="自动分配地址（DHCP）"
          checked={form.dhcp}
          onChange={(value) => set("dhcp", value)}
        />

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <div style={{ fontSize: 13, opacity: 0.8 }}>Peer 服务器</div>
          {peers.map((peer, index) => (
            <TextField
              key={index}
              label={index === 0 ? "初始节点" : "节点 " + (index + 1)}
              value={peer}
              style={{ width: "100%" }}
              onChange={(e) => {
                const next = [...peers];
                next[index] = e?.target.value ?? "";
                setPeers(next);
              }}
              inlineControls={
                <IconButton
                  style={{ width: 32, height: 32, minWidth: 32, marginLeft: 8 }}
                  onClick={() => setPeers(peers.filter((_, i) => i !== index))}
                >
                  <CloseIcon />
                </IconButton>
              }
            />
          ))}
          <ButtonItem layout="below" onClick={() => setPeers([...peers, ""])}>
            ＋ 添加节点
          </ButtonItem>
          <div style={{ fontSize: 11, opacity: 0.65 }}>
            支持 udp:// tcp:// wss:// derp://；只写 host:port 时按 tcp 处理。留空表示只做监听。
          </div>
        </div>

        <ToggleField
          label="高级设置"
          checked={showAdvanced}
          onChange={(value) => setShowAdvanced(value)}
        />
        {showAdvanced ? (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ fontSize: 12, opacity: 0.7 }}>开关</div>
            {FLAG_OPTIONS.map((flag) => (
              <ToggleField
                key={flag.key}
                label={flag.label}
                description={flag.description}
                checked={!!form.flags[flag.key]}
                onChange={(value) => setFlag(flag.key, value)}
              />
            ))}

            <div style={{ height: 4 }} />
            <div style={{ fontSize: 12, opacity: 0.7 }}>网络</div>
            <TextField
              style={{ width: "100%" }}
              label="主机名"
              value={form.hostname}
              onChange={(e) => set("hostname", e?.target.value ?? "")}
              description="留空使用设备默认主机名"
            />
            <TextField
              style={{ width: "100%" }}
              label="设备名"
              value={form.dev_name}
              onChange={(e) => set("dev_name", e?.target.value ?? "")}
              description="TUN 设备名，例如 deck0"
            />
            <TextField
              style={{ width: "100%" }}
              label="MTU"
              value={form.mtu}
              onChange={(e) => set("mtu", e?.target.value ?? "")}
              description="留空默认 1380"
            />
            <TextField
              style={{ width: "100%" }}
              label="SOCKS5 端口"
              value={form.socks5_port}
              onChange={(e) => set("socks5_port", e?.target.value ?? "")}
              description="留空关闭；设置后监听 127.0.0.1"
            />
            <TextField
              style={{ width: "100%" }}
              label="接收限速 (bps)"
              value={form.recv_limit}
              onChange={(e) => set("recv_limit", e?.target.value ?? "")}
              description="0 或留空表示不限制"
            />

            <div style={{ height: 4 }} />
            <div style={{ fontSize: 12, opacity: 0.7 }}>代理与路由</div>
            {LIST_FIELDS.map((field) => (
              <TextField
                key={field.key}
                style={{ width: "100%" }}
                label={field.label}
                value={form.lists[field.key] || ""}
                onChange={(e) => setList(field.key, e?.target.value ?? "")}
                description={field.hint || "多个值用逗号分隔"}
              />
            ))}
          </div>
        ) : null}

      </div>
    </ConfirmModal>
  );
}
