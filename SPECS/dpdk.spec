# RU: Опция для сборки только статических библиотек (--without shared).
# EN: Option to build static libraries only (--without shared).
%bcond_without shared

# RU: Опция для сборки без примеров.
# EN: Option to build without examples.
%bcond_with examples

# RU: Опция для сборки без инструментов.
# EN: Option to build without tools.
%bcond_without tools

# RU: Избегаем архитектурно-зависимого имени build-dir для воспроизводимости (doxygen).
# EN: Avoid architecture-specific build-dir name to improve reproducibility (doxygen).
%global         _vpath_builddir %{_vendor}-%{_target_os}-build

Name:           dpdk
Epoch:          2
Version:        24.11.1
Release:        1%{?dist}
Summary:        DPDK - a library for fast packet processing in user space
Summary(ru):    DPDK - библиотека для быстрой обработки пакетов в пользовательском пространстве
License:        BSD-3-Clause AND GPL-2.0-only AND LGPL-2.1-only
URL:            https://www.dpdk.org/
Source0:        https://fast.dpdk.org/rel/dpdk-%{version}.tar.xz

Packager:       NICE SOFT GROUP LLC (ООО "НАЙС СОФТ ГРУПП") 5024245440 <niceos@ncsgp.ru>
Vendor:         NiceSOFT
Distribution:   NiceOS.Core
BugURL:         https://bugs.niceos.ru/
VCS:            https://specs.niceos.ru/rmps/%{name}

# RU: DPDK активно использует оптимизации и asm-вставки; портирование на другие архитектуры ограничено.
# EN: DPDK relies on performance optimizations and assembly; portability is limited.
ExclusiveArch:  x86_64 i686 aarch64 ppc64le

BuildRequires:  gcc
BuildRequires:  kernel-headers
BuildRequires:  libpcap-devel
BuildRequires:  doxygen
BuildRequires:  /usr/bin/sphinx-build
BuildRequires:  zlib-devel
BuildRequires:  meson
BuildRequires:  numactl-devel
BuildRequires:  openssl-devel
BuildRequires:  python3-pyelftools
BuildRequires:  rdma-core-devel
BuildRequires:  libfdt-devel
BuildRequires:  libarchive-devel

%ifnarch %{ix86}
BuildRequires:  libbpf-devel
%endif

%description
DPDK (Data Plane Development Kit) is a set of libraries and drivers for fast
packet processing in user space. It is intended for high-performance networking
applications and can significantly improve throughput by using a user space
data plane and avoiding kernel networking overhead where applicable.

%description -l ru
DPDK (Data Plane Development Kit) — набор библиотек и драйверов для быстрой
обработки пакетов в пользовательском пространстве. Предназначен для
высокопроизводительных сетевых приложений и позволяет существенно повысить
производительность за счёт работы в user space и обхода лишних накладных расходов
сетевого стека ядра там, где это применимо.

%package        devel
Summary:        Development files for DPDK applications
Summary(ru):    Файлы для разработки приложений с использованием DPDK
Requires:       %{name}%{?_isa} = %{?epoch:%{epoch}:}%{version}-%{release} python3
Requires:       rdma-core-devel

%if ! %{with shared}
Provides:       %{name}-static = %{?epoch:%{epoch}:}%{version}-%{release}
%endif

%description    devel
This package contains development files for DPDK, including headers and
linker artifacts needed to build applications using the DPDK libraries.

%description -l ru devel
Подпакет devel содержит файлы для разработки, включая заголовочные файлы и
компоненты, необходимые для сборки приложений, использующих библиотеки DPDK.

%package        doc
Summary:        Documentation for DPDK
Summary(ru):    Документация для DPDK
BuildArch:      noarch

%description    doc
Documentation for DPDK, including user guides, reference material and examples.

%description -l ru doc
Документация для DPDK, включающая руководства пользователя, справочные материалы
и примеры.

%if %{with tools}
%package        tools
Summary:        Tools for working with DPDK
Summary(ru):    Инструменты для работы с DPDK
Requires:       %{name} = %{?epoch:%{epoch}:}%{version}-%{release}
Requires:       kmod pciutils findutils iproute python3-pyelftools

%description    tools
This subpackage contains helper tools and utilities for configuring, testing
and debugging DPDK-based applications.

%description -l ru tools
Подпакет tools содержит утилиты и инструменты для настройки, тестирования и
отладки приложений на базе DPDK.
%endif

%if %{with examples}
%package        examples
Summary:        Examples of using the DPDK library
Summary(ru):    Примеры использования библиотеки DPDK
BuildRequires:  libvirt-devel
BuildRequires:  make

%description    examples
Example applications demonstrating usage of the DPDK library.

%description -l ru examples
Примеры приложений, демонстрирующих использование библиотеки DPDK.
%endif

%global         sdkdir  %{_datadir}/%{name}
%global         docdir  %{_docdir}/%{name}
%global         incdir  %{_includedir}/%{name}
%global         pmddir  %{_libdir}/%{name}-pmds

%pretrans -p <lua>
-- RU: Очищаем директории перед созданием ссылок (Directory Replacement).
-- EN: Clean up directories before creating links (Directory Replacement).
-- RU: См. https://fedoraproject.org/wiki/Packaging:Directory_Replacement
-- EN: See https://fedoraproject.org/wiki/Packaging:Directory_Replacement

directories = {
    "/usr/share/dpdk/mk/exec-env/bsdapp",
    "/usr/share/dpdk/mk/exec-env/linuxapp"
}

for i,path in ipairs(directories) do
  st = posix.stat(path)
  if st and st.type == "directory" then
    status = os.rename(path, path .. ".rpmmoved")
    if not status then
      suffix = 0
      while not status do
        suffix = suffix + 1
        status = os.rename(path .. ".rpmmoved", path .. ".rpmmoved." .. suffix)
      end
      os.rename(path, path .. ".rpmmoved")
    end
  end
end

%prep
%autosetup -p1 -n dpdk%(awk -F. '{ if (NF > 2) print "-stable" }' <<<%{version})-%{version}

%build
CFLAGS="$(echo %{optflags} -fcommon)" \
%meson --includedir=include/dpdk \
       -Ddrivers_install_subdir=dpdk-pmds \
       -Denable_docs=true \
       -Dmachine=generic \
%if %{with examples}
       -Dexamples=all \
%endif
%if %{with shared}
       --default-library=shared
%else
       --default-library=static
%endif

%meson_build

%install
%meson_install

# Taken from debian/rules
rm -f %{buildroot}%{docdir}/html/.buildinfo
rm -f %{buildroot}%{docdir}/html/objects.inv
rm -rf %{buildroot}%{docdir}/html/.doctrees
find %{buildroot}%{_mandir}/ -type f -a ! -iname "*rte_*" -delete

%if %{with shared}
%post -p /sbin/ldconfig
%postun -p /sbin/ldconfig
%endif

%files
%{_bindir}/dpdk-testpmd
%{_bindir}/dpdk-proc-info
%if %{with shared}
%{_libdir}/*.so.*
%{pmddir}/*.so.*
%endif

%files        doc
%{docdir}

%files        devel
%{incdir}/
%{sdkdir}
%{_mandir}
%ghost %{sdkdir}/mk/exec-env/bsdapp
%ghost %{sdkdir}/mk/exec-env/linuxapp
%if %{with tools}
%exclude %{_bindir}/dpdk-*.py
%endif
%if %{with examples}
%exclude %{sdkdir}/examples/
%endif
%if ! %{with shared}
%{_libdir}/*.a
%exclude %{_libdir}/*.so
%exclude %{pmddir}/*.so
%else
%{_libdir}/*.so
%{pmddir}/*.so
%exclude %{_libdir}/*.a
%endif
%{_libdir}/pkgconfig/libdpdk.pc
%{_libdir}/pkgconfig/libdpdk-libs.pc

%if %{with tools}
%files        tools
%ifnarch %{ix86}
%{_bindir}/dpdk-dumpcap
%{_bindir}/dpdk-pdump
%endif
%{_bindir}/dpdk-graph
%{_bindir}/dpdk-test
%{_bindir}/dpdk-test-*
%{_bindir}/dpdk-*.py
%endif

%if %{with examples}
%files        examples
%{_bindir}/dpdk_example_*
%doc %{sdkdir}/examples
%endif

%changelog
* Sat Jan 10 2026 NiceOS Team <niceos@ncsgp.ru> - 24.11.1-1
- Initial build for NiceOS (Первая сборка для НАЙС.ОС)
