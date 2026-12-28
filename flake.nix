# =========================================================================
# Nix Flake 設定ファイル (nix-config エントリーポイント)
# =========================================================================
{
  description = "Home Manager configuration of nalt";

  inputs = {
    # Nixpkgs & Home Manager の入力ソース定義
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
    home-manager = {
      url = "github:nix-community/home-manager";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # Yazi Kanagawa Dragon フレーバーの入力ソース定義
    kanagawa-dragon-yazi = {
      url = "github:Naruto-Takahashi/kanagawa-dragon.yazi";
      flake = false;
    };

    # AI エージェント用スキルの上流リポジトリ (modules/ai/agent-skills)。
    # flake.lock で固定し、採用中のスキルに変更があった週だけ update-skills workflow が PR で更新する。
    # プロジェクト単位で使うスキルは flake input にせず、catalog.json の projectSkills で固定する。
    vercel-skills = {
      url = "github:vercel-labs/skills";
      flake = false;
    };
    anthropic-skills = {
      url = "github:anthropics/skills";
      flake = false;
    };
    vercel-agent-skills = {
      url = "github:vercel-labs/agent-skills";
      flake = false;
    };
    mattpocock-skills = {
      url = "github:mattpocock/skills";
      flake = false;
    };
    # Apple 流の流れるような動き・ジェスチャー設計を Web 向けに直したスキル (MIT)
    emilkowalski-skills = {
      url = "github:emilkowalski/skills";
      flake = false;
    };
    # 一次情報までたどるリサーチスキル (MIT)
    imozuru-skills = {
      url = "github:MaryCache/imozuru";
      flake = false;
    };
    # プロダクトのローンチ動画を HTML + GSAP で作るスキル (MIT)。bin/om が repo 直下の cli/ を使うので repo ごと取り込む
    huashu-motion-skills = {
      url = "github:alchaincyf/huashu-motion";
      flake = false;
    };
    # X (Twitter) の投稿・スレッド・返信を、ログインも API キーも無しで読むスキル (MIT)。リポジトリ直下がスキル本体
    x-post-reader-skills = {
      url = "github:escape9th/x-post-reader";
      flake = false;
    };

    # Pre-built nix-index データベース (command-not-found / comma 高速化)
    nix-index-database = {
      url = "github:nix-community/nix-index-database";
      inputs.nixpkgs.follows = "nixpkgs";
    };

    # nix-darwin の入力ソース定義
    darwin = {
      url = "github:LnL7/nix-darwin";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    inputs@{
      nixpkgs,
      home-manager,
      kanagawa-dragon-yazi,
      darwin,
      nix-index-database,
      ...
    }:
    let
      # 全モジュールに渡す追加引数 (使わないモジュールは単に受け取らない)
      specialArgs = {
        inherit kanagawa-dragon-yazi;
        skillSources = {
          inherit (inputs)
            vercel-skills
            anthropic-skills
            vercel-agent-skills
            mattpocock-skills
            emilkowalski-skills
            imozuru-skills
            huashu-motion-skills
            x-post-reader-skills
            ;
        };
      };

      # スタンドアロン Home Manager 構成 (Linux 系ホスト)
      mkHome =
        host:
        home-manager.lib.homeManagerConfiguration {
          pkgs = nixpkgs.legacyPackages."x86_64-linux";
          modules = [
            ./hosts/${host}
            nix-index-database.homeModules.nix-index
          ];
          extraSpecialArgs = specialArgs;
        };

      # NixOS / nix-darwin に組み込む Home Manager の共通設定
      hmIntegration = host: {
        home-manager.useGlobalPkgs = true;
        home-manager.useUserPackages = true;
        home-manager.users.nalt = import ./hosts/${host};
        home-manager.extraSpecialArgs = specialArgs;
        home-manager.backupFileExtension = "backup";
        home-manager.sharedModules = [
          nix-index-database.homeModules.nix-index
        ];
      };

      forSystems = f: nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-darwin" ] f;
    in
    {
      homeConfigurations = {
        # WSL環境用プロファイル
        "wsl" = mkHome "wsl";

        # rootless podman (distrobox) コンテナ内のCLI専用プロファイル
        "distrobox" = mkHome "distrobox";

        # 実データ非共有コンテナ(wslc等)内のCLI専用プロファイル
        "sandbox" = mkHome "sandbox";

        # Mac は nix-darwin (darwinConfigurations.mac) 経由の Home Manager に一本化している。
        # スタンドアロン版を併存させると CI が実運用と別の経路を検証することになるため置かない。
      };

      # NixOS環境用プロファイル
      nixosConfigurations."nixos" = nixpkgs.lib.nixosSystem {
        system = "x86_64-linux";
        modules = [
          ./hosts/nixos/configuration.nix
          home-manager.nixosModules.home-manager
          (hmIntegration "nixos")
        ];
      };

      # Mac (nix-darwin) 環境用プロファイル。MacBook / Mac mini 共通
      darwinConfigurations."mac" = darwin.lib.darwinSystem {
        system = "aarch64-darwin";
        modules = [
          ./hosts/mac/darwin.nix
          home-manager.darwinModules.home-manager
          (hmIntegration "mac")
        ];
      };

      # コードフォーマッタ (`nix fmt` でリポジトリ全体を整形)
      formatter = forSystems (system: nixpkgs.legacyPackages.${system}.nixfmt-tree);
    };
}
