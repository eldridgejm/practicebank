{
  description = "Python package for creating banks of practice problems.";

  inputs.nixpkgs.url = github:NixOS/nixpkgs/nixos-26.05;

  inputs.panprob.url = github:eldridgejm/panprob/0.1.7;
  inputs.panprob.inputs.nixpkgs.follows = "nixpkgs";

  # smartconfig has no flake; it is built below against this flake's nixpkgs
  inputs.smartconfig = { url = github:eldridgejm/smartconfig/0.8.1; flake = false; };

  outputs = {
    self,
    nixpkgs,
    panprob,
    smartconfig,
  }: let
    supportedSystems = ["x86_64-linux" "x86_64-darwin" "aarch64-darwin"];
    forAllSystems = f: nixpkgs.lib.genAttrs supportedSystems (system: f system);
  in {
    practicebank = forAllSystems (
      system:
        with import nixpkgs {system = "${system}";};
        let
          smartconfig-pkg = python3Packages.buildPythonPackage {
            pname = "smartconfig";
            version = "0.8.1";
            src = smartconfig;
            pyproject = true;
            build-system = [python3Packages.hatchling];
            dependencies = [python3Packages.jinja2];
          };
        in
          python3Packages.buildPythonPackage rec {
            name = "practicebank";
            src = ./.;
            propagatedBuildInputs = with python3Packages; [
              pyyaml
              rich
              panprob.defaultPackage.${system}
              smartconfig-pkg
            ];
            nativeBuildInputs = (with python3Packages; [pytest sphinx pip]) ++ [(python3Packages.sphinx-rtd-theme or python3Packages.sphinx_rtd_theme)];
            pyproject = true;
            build-system = [ python3Packages.setuptools ];
            doCheck = true;
          }
    );

    # Export a truly isolated application (only bin/, no propagatedBuildInputs)
    # This prevents PYTHONPATH pollution when used in mkShell buildInputs
    defaultPackage = forAllSystems (
      system:
        let
          pkgs = import nixpkgs {system = "${system}";};
          app = pkgs.python3Packages.toPythonApplication self.practicebank.${system};
        in
          pkgs.runCommand "practicebank" {
            meta = app.meta or {};
          } ''
            mkdir -p $out/bin
            for f in ${app}/bin/*; do
              ln -s "$f" $out/bin/
            done
          ''
    );

    # Export the library form for consumers who need it as a Python dependency
    lib = forAllSystems (
      system:
        self.practicebank.${system}
    );
  };
}
