{ pkgs, ... }:
{
  home.packages = [ pkgs.android-tools ];
  home.file."Library/LaunchAgents/com.nalt.muse-echo-reconnect.plist".source =
    ./com.nalt.muse-echo-reconnect.plist;
  home.file."Library/LaunchAgents/com.nalt.voxmate-muse.plist".source =
    ./com.nalt.voxmate-muse.plist;
}
