# =========================================================================
# Vivaldi の Linux 用ラッパー (NixOS / WSL)
# =========================================================================
# CSS の設定は全ホスト共通の default.nix にある。
{ pkgs, ... }:

{
  home.packages = [
    # vivaldiのラッパーパッケージ：XRDPセッション（DISPLAY>=10）時はプロファイルを分けて多重起動できるようにします．
    (pkgs.stdenv.mkDerivation {
      name = "vivaldi-wrapped";
      phases = [ "installPhase" ];
      installPhase = ''
                mkdir -p $out/bin
                cat <<EOF > $out/bin/vivaldi
        #!/usr/bin/env bash
        display_num=\$(echo \$DISPLAY | cut -d: -f2 | cut -d. -f1)
        if [ -f /run/current-system/sw/bin/vivaldi ]; then
          REAL_VIVALDI="/run/current-system/sw/bin/vivaldi"
        elif [ -f /etc/profiles/per-user/nalt/bin/vivaldi ]; then
          REAL_VIVALDI="/etc/profiles/per-user/nalt/bin/vivaldi"
        elif [ -f /usr/bin/vivaldi-stable ]; then
          REAL_VIVALDI="/usr/bin/vivaldi-stable"
        else
          REAL_VIVALDI=\$(which -a vivaldi vivaldi-stable | grep -v "/.nix-profile/bin" | grep -v "/etc/profiles" | head -n 1)
        fi

        if [ -n "\$display_num" ] && [ "\$display_num" -ge 10 ]; then
          exec "\$REAL_VIVALDI" --user-data-dir="\$HOME/.config/vivaldi-remote" "\$@"
        else
          exec "\$REAL_VIVALDI" "\$@"
        fi
        EOF
                chmod +x $out/bin/vivaldi
                ln -s vivaldi $out/bin/vivaldi-stable
      '';
    })
  ];
}
