# Version is injected by packaging/rpm/Makefile via `zfr version`.
# RPM Version cannot contain '-'; use `zfr version -r` (hyphens → '_').
# srcversion is the unsanitized Meson/git version and names the tarball.
%{!?version:%global version 0.0.0}
%{!?srcversion:%global srcversion %{version}}
# Python / script package — no ELF debuginfo payloads.
%global debug_package %{nil}

Name:           xprinter-tools
Version:        %{version}
Release:        1%{?dist}
Summary:        Multi-model Xprinter label printer control tools
BuildArch:      noarch

License:        AGPL-3.0-or-later
URL:            https://github.com/lenik/xprinter-tools
Packager:       Lenik <xprinter-tools@bodz.net>
Source0:        %{name}-%{srcversion}.tar.xz

BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3
BuildRequires:  python3-pillow
BuildRequires:  python3-labelutils
BuildRequires:  gettext
BuildRequires:  asciidoctor
BuildRequires:  pandoc
BuildRequires:  texinfo

Requires:       python3
Requires:       python3-pillow
Requires:       python3-labelutils
Recommends:     python3-markdown
Recommends:     weasyprint
Recommends:     python3-pymupdf

%description
xprinter-tools provides the xprinter CLI for controlling Xprinter thermal
label printers by model (for example t461 / XP-T461B / XP-T461E), including
diagnostics, cutter control, and TSPL test printing.

%prep
%setup -q -n %{name}-%{srcversion}

%build
meson setup build \
    --prefix=%{_prefix} \
    --bindir=%{_bindir} \
    --datadir=%{_datadir} \
    --mandir=%{_mandir} \
    --sysconfdir=%{_sysconfdir} \
    --localstatedir=%{_localstatedir} \
    --buildtype=plain
meson compile -C build

%install
meson install -C build --destdir=%{buildroot}

%files
%{_bindir}/xprinter
%{_datadir}/bash-completion/completions/xprinter
%{_mandir}/man1/xprinter.1*
%{_datadir}/doc/%{name}/
%{_datadir}/locale/*/LC_MESSAGES/xprinter-tools.mo
/usr/lib/python3*/site-packages/xplib/

%changelog
* Sat Dec 12 2026 Lenik <xprinter-tools@bodz.net>
- Fix installed file list (commons.py + xplib) and soft runtime recommends.
* Thu Aug 20 2026 Lenik <xprinter-tools@bodz.net>
- Align spec with debian/control (Meson, AGPL-3.0-or-later).
- Version comes from `zfr version`, the same method meson.build uses.
