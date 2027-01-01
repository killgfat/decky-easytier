import React, { useState } from "react";
import {
  ModalRoot,
  DialogBody,
  ButtonItem,
  Field,
  ConfirmModal,
  Menu,
  MenuItem,
  showContextMenu,
  showModal,
} from "@decky/ui";
import { CoreStatus, Profile, ProfileDraft } from "./api";
import { ProfileEditorModal } from "./ProfileEditorModal";
import { IconButton, MoreIcon } from "./IconButton";

interface Props {
  profiles: Profile[];
  status: CoreStatus | null;
  busy: boolean;
  onSave: (payload: Partial<ProfileDraft>) => Promise<boolean>;
  onDelete: (profile: Profile) => Promise<void>;
  onReload: () => Promise<Profile[]>;
  closeModal?: () => void;
}

export function ProfileManagerModal(props: Props) {
  const [list, setList] = useState<Profile[]>(props.profiles);

  const reload = async () => {
    const next = await props.onReload();
    setList(next);
    return next;
  };

  const askDelete = (profile: Profile) =>
    showModal(
      <ConfirmModal
        strTitle="删除配置"
        strDescription={"确定删除「" + profile.name + "」？该操作不可撤销。"}
        strOKButtonText="删除"
        bDestructiveWarning
        onOK={async () => {
          await props.onDelete(profile);
          await reload();
        }}
      />
    );

  const openEditor = (profile?: Profile) =>
    showModal(
      <ProfileEditorModal
        profile={profile}
        onSave={async (payload) => {
          const ok = await props.onSave(payload);
          if (ok) await reload();
          return ok;
        }}
        onDelete={
          profile
            ? async () => {
                askDelete(profile);
              }
            : undefined
        }
      />
    );

  const openMenu = (profile: Profile, event?: MouseEvent) => {
    const target = (event?.currentTarget as EventTarget) || window;
    showContextMenu(
      <Menu label="配置操作">
        <MenuItem onSelected={() => openEditor(profile)}>编辑</MenuItem>
        <MenuItem
          onSelected={() => {
            askDelete(profile);
          }}
          tone="destructive"
        >
          删除
        </MenuItem>
      </Menu>,
      target
    );
  };

  return (
    <ModalRoot onCancel={props.closeModal} closeModal={props.closeModal} bAllowFullSize={false}>
      <DialogBody>
        <h2 style={{ margin: "0 0 2px", fontSize: 18, fontWeight: 600 }}>配置管理</h2>
        <div style={{ fontSize: 11, opacity: 0.65, padding: "0 0 10px" }}>
          {props.status?.running
            ? "当前已连接 · " + (props.status.profile_name || "未命名")
            : "当前未连接"}
        </div>

        {list.length === 0 ? (
          <div style={{ fontSize: 12, opacity: 0.7, padding: "8px 0" }}>
            还没有配置，点下面「新建配置」开始。
          </div>
        ) : (
          list.map((profile) => {
            const running = props.status?.profile_id === profile.id;
            const autostart = props.status?.autostart_id === profile.id;
            return (
              <Field
                label={
                  <span>
                    {profile.name}
                    {running ? <span style={{ color: "#59bf40" }}>{"　运行中"}</span> : null}
                    {autostart ? <span style={{ opacity: 0.7 }}>{"　自启"}</span> : null}
                  </span>
                }
                description={
                  profile.network_name +
                  " · " +
                  (profile.dhcp ? "DHCP" : profile.ipv4 || "未填 IP") +
                  (profile.has_secret ? " · 已设密钥" : "")
                }
                children={
                  <IconButton onClick={(event) => openMenu(profile, event)}>
                    <MoreIcon />
                  </IconButton>
                }
              />
            );
          })
        )}

        <div style={{ height: 10 }} />
        <ButtonItem layout="below" onClick={() => openEditor()}>
          ＋ 新建配置
        </ButtonItem>

        <div style={{ height: 8 }} />
        <ButtonItem layout="below" onClick={props.closeModal}>
          关闭
        </ButtonItem>

        <div style={{ fontSize: 11, opacity: 0.6, marginTop: 12 }}>
          EasyTier {props.status?.version || "v2.7.2"} · RPC{" "}
          {props.status?.rpc_portal || "127.0.0.1:15890"}
        </div>
      </DialogBody>
    </ModalRoot>
  );
}
