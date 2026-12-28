# Changelog

## [0.8.0](https://github.com/vexxhost/atmosphere.common/compare/v0.7.1...v0.8.0) (2026-12-28)


### Features

* **openbao:** add HA Raft OpenBao role ([#136](https://github.com/vexxhost/atmosphere.common/issues/136)) ([9ffbb1d](https://github.com/vexxhost/atmosphere.common/commit/9ffbb1de91aa3a1b3822286768a8fc042ce71ffd))

## [0.7.1](https://github.com/vexxhost/atmosphere.common/compare/v0.7.0...v0.7.1) (2026-09-17)


### Bug Fixes

* **secretgen:** render release manifest before applying ([#123](https://github.com/vexxhost/atmosphere.common/issues/123)) ([01262bc](https://github.com/vexxhost/atmosphere.common/commit/01262bcb8a278069570ff371cc97da172b4065f0))

## [0.7.0](https://github.com/vexxhost/atmosphere.common/compare/v0.6.0...v0.7.0) (2026-05-21)


### Features

* **glance_image:** migrate role into common ([#111](https://github.com/vexxhost/atmosphere.common/issues/111)) ([d68f973](https://github.com/vexxhost/atmosphere.common/commit/d68f9732717a807b5cb58b4acfeeb3f2334ce3b2))
* **glance:** install qemu utilities via role dependency ([#115](https://github.com/vexxhost/atmosphere.common/issues/115)) ([2e8b73d](https://github.com/vexxhost/atmosphere.common/commit/2e8b73d56a7c484ebb340e3557a3048246c91307))

## [0.6.0](https://github.com/vexxhost/atmosphere.common/compare/v0.5.0...v0.6.0) (2026-02-17)


### Features

* add external-secrets ([#75](https://github.com/vexxhost/atmosphere.common/issues/75)) ([0d97a66](https://github.com/vexxhost/atmosphere.common/commit/0d97a666e7d642ebfb2987f7842b6f50a0721092))
* add secretgen_controller role ([#108](https://github.com/vexxhost/atmosphere.common/issues/108)) ([e438220](https://github.com/vexxhost/atmosphere.common/commit/e43822059c5600b9e3311e8566f05b28d9d7f33e))


### Bug Fixes

* correct helm chart version format and update image reference ([145d75d](https://github.com/vexxhost/atmosphere.common/commit/145d75d54ab77d0fee206849e898d725d15feb96))
* use full path for flux cli ([c0624a0](https://github.com/vexxhost/atmosphere.common/commit/c0624a0c26348e1acd7e5fe58c03c347296b5c25))

## [0.5.0](https://github.com/vexxhost/atmosphere.common/compare/v0.4.0...v0.5.0) (2025-06-09)


### Miscellaneous Chores

* release 0.5.0 ([8c3f870](https://github.com/vexxhost/atmosphere.common/commit/8c3f870b0abdfd75970812f814ac15965eaa402d))

## [0.4.0](https://github.com/vexxhost/atmosphere.common/compare/v0.3.0...v0.4.0) (2025-05-13)


### Features

* add metrics server ([#31](https://github.com/vexxhost/atmosphere.common/issues/31)) ([7ea7e0f](https://github.com/vexxhost/atmosphere.common/commit/7ea7e0fa4e29dc1a93c647aee5e7a160b0f9417f))

## [0.3.0](https://github.com/vexxhost/atmosphere.common/compare/v0.2.0...v0.3.0) (2025-04-29)


### Features

* add dellhw exporter ([#28](https://github.com/vexxhost/atmosphere.common/issues/28)) ([9aae639](https://github.com/vexxhost/atmosphere.common/commit/9aae639f8fcf9eec796f1f712a53e11c27e86e4e))

## [0.2.0](https://github.com/vexxhost/atmosphere.common/compare/v0.1.3...v0.2.0) (2025-04-14)


### Features

* Add "download_artifact" ([#17](https://github.com/vexxhost/atmosphere.common/issues/17)) ([cd7f466](https://github.com/vexxhost/atmosphere.common/commit/cd7f466a772c31c51ae6ce251adf3b0a1bf99c18))
* add baremetal operator ([#24](https://github.com/vexxhost/atmosphere.common/issues/24)) ([2045964](https://github.com/vexxhost/atmosphere.common/commit/2045964914b154871d6a2a8bf295401a11567ba6))
* add ironic standalone ([#23](https://github.com/vexxhost/atmosphere.common/issues/23)) ([1dc25ee](https://github.com/vexxhost/atmosphere.common/commit/1dc25ee22f0c570b4cea35c0ab90e58e965fcd8b))
* add ironic standalone operator ([#18](https://github.com/vexxhost/atmosphere.common/issues/18)) ([75efaee](https://github.com/vexxhost/atmosphere.common/commit/75efaee6867596dfc906ec7f6e2d1d15116fe115))
* rename to atmosphere.common ([#15](https://github.com/vexxhost/atmosphere.common/issues/15)) ([41434dd](https://github.com/vexxhost/atmosphere.common/commit/41434ddde3ff074dcd69de2c7518012e3ec324d6))


### Documentation

* updated README for usage instructions ([1e6731b](https://github.com/vexxhost/atmosphere.common/commit/1e6731b3e81891ddd14408df099428c6508deadc))

## [0.1.3](https://github.com/vexxhost/atmosphere.common/compare/v0.1.2...v0.1.3) (2025-04-11)


### Miscellaneous Chores

* release 0.1.3 ([7faa34d](https://github.com/vexxhost/atmosphere.common/commit/7faa34d026178359a540727908f6ccb9ad9d85cf))

## [0.1.2](https://github.com/vexxhost/atmosphere.common/compare/v0.1.1...v0.1.2) (2025-04-11)


### Bug Fixes

* switch to .yml ([a1508f3](https://github.com/vexxhost/atmosphere.common/commit/a1508f3d84e9015f12f2db0b0d5de7c27e12e62e))

## [0.1.1](https://github.com/vexxhost/atmosphere.common/compare/v0.1.0...v0.1.1) (2025-04-11)


### Miscellaneous Chores

* release 0.1.1 ([2db7a39](https://github.com/vexxhost/atmosphere.common/commit/2db7a39763b6bcf7194d1a5d9ee1580aa3cbb905))

## 0.1.0 (2025-04-11)


### Features

* add initial commit ([#1](https://github.com/vexxhost/atmosphere.common/issues/1)) ([f36f56d](https://github.com/vexxhost/atmosphere.common/commit/f36f56d4c834a2a87a299edb648a41a41bd61e14))


### Bug Fixes

* **ci:** release 0.1.0 ([50f4429](https://github.com/vexxhost/atmosphere.common/commit/50f442994b355ba0f7b30246e71058475f81393d))
* **release:** Revert to simple version-type ([6a603f6](https://github.com/vexxhost/atmosphere.common/commit/6a603f6867885c5cf277c0e34c8728b8562b76e0))


### Miscellaneous Chores

* release 0.1.0 ([0d67916](https://github.com/vexxhost/atmosphere.common/commit/0d679165b9af7cfeb6941c21cbd019402f5d00a8))
