# SPDX-License-Identifier: AGPL-3.0-or-later
# WiX MSI: <pkg>-<ver>.msi
#
# Native Windows: build.cmd → build.ps1 (cmd.exe / PowerShell).
# Linux: optional wixl; otherwise .build-host to Windows.
# Remote Windows: host.sh runs packaging\win32\wix\build.cmd via cmd/ps.

include ../../lib/common.mk

KIND    := wix
OUTDIR  := $(CURDIR)/out
STAGE   := $(CURDIR)/stage
WXS     := $(CURDIR)/product.wxs
FILES   := $(CURDIR)/files.wxs
ARTIFACT := $(OUTDIR)/$(NAME)-$(VERSION).msi
GEN_FILES := $(CURDIR)/gen-files-wxs.py

.PHONY: all local wixl clean

all:
	"$(HOST_SH)" run $(KIND) -- $(MAKE) -C "$(CURDIR)" local

local:
ifeq ($(OS),Windows_NT)
	cmd.exe /c "$(CURDIR)/build.cmd" -Name "$(NAME)" -Version "$(VERSION)" -SrcDir "$(SRCDIR)"
else
	@set -e; \
	if [ -d "$(CURDIR)/../mingw/stage" ] && [ -n "$$(find "$(CURDIR)/../mingw/stage" -type f 2>/dev/null | head -1)" ] \
		&& command -v wixl >/dev/null 2>&1; then \
		$(MAKE) -C "$(CURDIR)" wixl; \
	else \
		echo "wix: skip (need populated ../mingw/stage and wixl)" >&2; \
		exit 0; \
	fi
endif

wixl: $(ARTIFACT)

$(ARTIFACT): $(WXS)
	mkdir -p "$(OUTDIR)" "$(STAGE)"
	@set -e; \
	if [ -d "$(CURDIR)/../mingw/stage" ] && [ -n "$$(find "$(CURDIR)/../mingw/stage" -type f 2>/dev/null | head -1)" ]; then \
		rm -rf "$(STAGE)" && mkdir -p "$(STAGE)" && cp -a "$(CURDIR)/../mingw/stage/." "$(STAGE)/"; \
	elif "$(HOST_SH)" can-local mingw; then \
		$(MAKE) -C "$(CURDIR)/../mingw" local; \
		rm -rf "$(STAGE)" && mkdir -p "$(STAGE)" && cp -a "$(CURDIR)/../mingw/stage/." "$(STAGE)/"; \
	else \
		echo "wix (wixl): need ../mingw/stage first" >&2; \
		exit 1; \
	fi; \
	if command -v heat.exe >/dev/null 2>&1; then \
		heat.exe dir "$(STAGE)" -gg -sfrag -srd -cg AppFiles -dr INSTALLDIR \
			-var var.StageDir -out "$(FILES)"; \
	else \
		python3 "$(GEN_FILES)" "$(STAGE)" "$(FILES)"; \
	fi; \
	if command -v wixl >/dev/null 2>&1; then \
		wixl -D PkgName=$(NAME) -D PkgVersion=$(VERSION) \
			-D StageDir="$(STAGE)" \
			-o "$(ARTIFACT)" "$(WXS)" "$(FILES)"; \
	else \
		echo "wix: on Unix use wixl, or build-host to a Windows machine (cmd/ps)" >&2; \
		exit 1; \
	fi
	@echo "$(ARTIFACT)"

clean:
	rm -rf "$(OUTDIR)" "$(STAGE)" "$(CURDIR)/build" "$(FILES)" "$(CURDIR)"/*.wixobj
