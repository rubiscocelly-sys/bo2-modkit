# 资源池预算表（阶段 0 实测）

数据来源：`Unlinker.exe --list` 逐 zone 统计「自带」资源（`类型, 名字`）；`类型, ,名字` 记为外部引用，不占池。统计脚本 `stage0_scan.py`，原始输出 `raw/<zone>.txt`。

池上限取自 `games\t6mp.exe` 池大小表 `0xD4AFD0`（`re_lib` 直接读）：image 5376、material 4992、xmodel 1400、xanim 5200、techset 2048。

常驻基线（各池各自相加，image 用游戏内实测值 3640，见 `docs/limits.md`）：image 3640、material 3294、xmodel 516、xanim 4322、techset 280 ≈ common_mp 1522 + patch_mp 708 + code_post_gfx_mp 1298 + common_patch_mp 11 + dlc0_load_mp 1 + dlc1_load_mp 5 + dlc2_load_mp 4 + dlc3_load_mp 4 + dlc4_load_mp 4。

`ui_mp`（image 525）与 `patch_ui_mp`（image 235）是前端 zone，进图时不在池里 —— 用 Requiem 实测的 3640 反推可以确认（1522+1298+708+~110）。

mod 占用按任务书给的 mp_weaponforge（多人物合集）：image 810、material 404、xmodel 82、xanim 18。


## 1. 原版池（不装 mod）剩余

| 地图 | 阵营 zone | image 用/余 | material 用/余 | xmodel 用/余 | xanim 用/余 | techset 用/余 |
|---|---|---|---|---|---|---|
| mp_village | mp_village|f_seals_mp|f_pmc_mp | 5210 / **166** | 4649 / 343 | 1065 / 335 | 4326 / 874 | 485 / 1563 |
| mp_frostbite | mp_frostbite|f_seals_snow_mp|f_pmc_snow_mp | 5164 / **212** | 4365 / 627 | 1103 / 297 | 4335 / 865 | 420 / 1628 |
| mp_vertigo | mp_vertigo|f_isa_mp|f_cd_mp | 5155 / **221** | 4417 / 575 | 1049 / 351 | 4334 / 866 | 450 / 1598 |
| mp_takeoff | mp_takeoff|f_fbi_mp|f_pmc_mp | 5125 / **251** | 4425 / 567 | 1043 / 357 | 4338 / 862 | 448 / 1600 |
| mp_nightclub | mp_nightclub|f_seals_mp|f_pmc_mp | 5123 / **253** | 4590 / 402 | 1121 / 279 | 4330 / 870 | 523 / 1525 |
| mp_drone | mp_drone|f_seals_mp|f_pla_mp | 5114 / **262** | 4398 / 594 | 1001 / 399 | 4343 / 857 | 445 / 1603 |
| mp_slums | mp_slums|f_seals_mp|f_pla_mp | 5112 / **264** | 4696 / 296 | 934 / 466 | 4326 / 874 | 494 / 1554 |
| mp_magma | mp_magma|f_seals_mp|f_pla_mp | 5104 / **272** | 4476 / 516 | 1001 / 399 | 4334 / 866 | 467 / 1581 |
| mp_overflow | mp_overflow|f_seals_mp|f_pmc_mp | 5102 / **274** | 4703 / 289 | 1027 / 373 | 4329 / 871 | 462 / 1586 |
| mp_meltdown | mp_meltdown|f_seals_mp|f_pla_mp | 5098 / **278** | 4458 / 534 | 1031 / 369 | 4322 / 878 | 441 / 1607 |
| mp_mirage | mp_mirage|f_seals_mp|f_pla_mp | 5091 / **285** | 4441 / 551 | 1036 / 364 | 4328 / 872 | 464 / 1584 |
| mp_studio | mp_studio|f_fbi_mp|f_pmc_mp | 5088 / **288** | 4271 / 721 | 966 / 434 | 4347 / 853 | 427 / 1621 |
| mp_la | mp_la|f_fbi_mp|f_pmc_mp | 5070 / **306** | 4570 / 422 | 1131 / 269 | 4327 / 873 | 448 / 1600 |
| mp_downhill | mp_downhill|f_seals_snow_mp|f_pmc_snow_mp | 5064 / **312** | 4265 / 727 | 1006 / 394 | 4329 / 871 | 437 / 1611 |
| mp_hydro | mp_hydro|f_isa_mp|f_cd_mp | 5056 / **320** | 4344 / 648 | 982 / 418 | 4330 / 870 | 445 / 1603 |
| mp_concert | mp_concert|f_seals_mp|f_pmc_mp | 5039 / **337** | 4504 / 488 | 1039 / 361 | 4331 / 869 | 453 / 1595 |
| mp_nuketown_2020 | mp_nuketown_2020|f_seals_mp|f_pmc_mp | 5037 / **339** | 4208 / 784 | 963 / 437 | 4330 / 870 | 402 / 1646 |
| mp_dockside | mp_dockside|f_seals_mp|f_pla_mp | 5028 / **348** | 4333 / 659 | 1016 / 384 | 4329 / 871 | 410 / 1638 |
| mp_uplink | mp_uplink|f_seals_wet_mp|f_pla_wet_mp | 4997 / **379** | 4307 / 685 | 1063 / 337 | 4337 / 863 | 440 / 1608 |
| mp_express | mp_express|f_fbi_mp|f_pmc_mp | 4950 / **426** | 4230 / 762 | 901 / 499 | 4323 / 877 | 447 / 1601 |
| mp_raid | mp_raid|f_fbi_mp|f_pmc_mp | 4949 / **427** | 4307 / 685 | 960 / 440 | 4324 / 876 | 468 / 1580 |
| mp_paintball | mp_paintball|f_fbi_mp|f_pmc_mp | 4937 / **439** | 4314 / 678 | 972 / 428 | 4327 / 873 | 453 / 1595 |
| mp_socotra | mp_socotra|f_seals_mp|f_pmc_mp | 4877 / **499** | 4670 / 322 | 958 / 442 | 4332 / 868 | 477 / 1571 |
| mp_skate | mp_skate|f_fbi_mp|f_pmc_mp | 4873 / **503** | 4595 / 397 | 992 / 408 | 4329 / 871 | 495 / 1553 |
| mp_hijacked | mp_hijacked|f_seals_mp|f_pmc_mp | 4816 / **560** | 4108 / 884 | 984 / 416 | 4327 / 873 | 429 / 1619 |
| mp_turbine | mp_turbine|f_seals_mp|f_pmc_mp | 4694 / **682** | 4042 / 950 | 873 / 527 | 4326 / 874 | 410 / 1638 |
| mp_bridge | mp_bridge|f_fbi_mp|f_pmc_mp | 4629 / **747** | 3941 / 1051 | 905 / 495 | 4336 / 864 | 401 / 1647 |
| mp_pod | mp_pod|f_seals_mp|f_pla_mp | 4620 / **756** | 4053 / 939 | 846 / 554 | 4347 / 853 | 409 / 1639 |
| mp_carrier | mp_carrier|f_seals_mp|f_pla_mp | 4574 / **802** | 3979 / 1013 | 865 / 535 | 4324 / 876 | 416 / 1632 |
| mp_dig | mp_dig|f_isa_mp|f_cd_mp | 4304 / **1072** | 3837 / 1155 | 833 / 567 | 4331 / 869 | 372 / 1676 |
| mp_castaway | mp_castaway|f_isa_sand_mp|f_cd_sand_mp | 4190 / **1186** | 3694 / 1298 | 741 / 659 | 4343 / 857 | 373 / 1675 |

## 2. 装 mp_weaponforge（多人物合集）后还能不能放下

「余量」= 池上限 − 该图占用 − mod 占用；负数 = 放不下。

| 地图 | image 余量 | material 余量 | xmodel 余量 | xanim 余量 | 结论 |
|---|---|---|---|---|---|
| mp_village | -644 | -61 | 253 | 856 | 放不下（先满 image） |
| mp_frostbite | -598 | 223 | 215 | 847 | 放不下（先满 image） |
| mp_vertigo | -589 | 171 | 269 | 848 | 放不下（先满 image） |
| mp_takeoff | -559 | 163 | 275 | 844 | 放不下（先满 image） |
| mp_nightclub | -557 | -2 | 197 | 852 | 放不下（先满 image） |
| mp_drone | -548 | 190 | 317 | 839 | 放不下（先满 image） |
| mp_slums | -546 | -108 | 384 | 856 | 放不下（先满 image） |
| mp_magma | -538 | 112 | 317 | 848 | 放不下（先满 image） |
| mp_overflow | -536 | -115 | 291 | 853 | 放不下（先满 image） |
| mp_meltdown | -532 | 130 | 287 | 860 | 放不下（先满 image） |
| mp_mirage | -525 | 147 | 282 | 854 | 放不下（先满 image） |
| mp_studio | -522 | 317 | 352 | 835 | 放不下（先满 image） |
| mp_la | -504 | 18 | 187 | 855 | 放不下（先满 image） |
| mp_downhill | -498 | 323 | 312 | 853 | 放不下（先满 image） |
| mp_hydro | -490 | 244 | 336 | 852 | 放不下（先满 image） |
| mp_concert | -473 | 84 | 279 | 851 | 放不下（先满 image） |
| mp_nuketown_2020 | -471 | 380 | 355 | 852 | 放不下（先满 image） |
| mp_dockside | -462 | 255 | 302 | 853 | 放不下（先满 image） |
| mp_uplink | -431 | 281 | 255 | 845 | 放不下（先满 image） |
| mp_express | -384 | 358 | 417 | 859 | 放不下（先满 image） |
| mp_raid | -383 | 281 | 358 | 858 | 放不下（先满 image） |
| mp_paintball | -371 | 274 | 346 | 855 | 放不下（先满 image） |
| mp_socotra | -311 | -82 | 360 | 850 | 放不下（先满 image） |
| mp_skate | -307 | -7 | 326 | 853 | 放不下（先满 image） |
| mp_hijacked | -250 | 480 | 334 | 855 | 放不下（先满 image） |
| mp_turbine | -128 | 546 | 445 | 856 | 放不下（先满 image） |
| mp_bridge | -63 | 647 | 413 | 846 | 放不下（先满 image） |
| mp_pod | -54 | 535 | 472 | 835 | 放不下（先满 image） |
| mp_carrier | -8 | 609 | 453 | 858 | 放不下（先满 image） |
| mp_dig | 262 | 751 | 485 | 851 | 放得下（最紧 image 262） |
| mp_castaway | 376 | 894 | 577 | 839 | 放得下（最紧 image 376） |

## 3. 多队模式（faction_multiteam）

| 地图 | 阵营 zone | image 余量 | material 余量 | 结论 |
|---|---|---|---|---|
| mp_village | faction_multiteam_mp | -699 | -93 | 放不下 |
| mp_vertigo | faction_multiteam_mp | -659 | 148 | 放不下 |
| mp_frostbite | faction_multiteam_snow_mp | -638 | 203 | 放不下 |
| mp_takeoff | faction_multiteam_mp | -628 | 125 | 放不下 |
| mp_nightclub | faction_multiteam_mp | -612 | -34 | 放不下 |
| mp_drone | faction_multiteam_mp | -591 | 164 | 放不下 |
| mp_overflow | faction_multiteam_mp | -591 | -147 | 放不下 |
| mp_studio | faction_multiteam_mp | -591 | 279 | 放不下 |
| mp_slums | faction_multiteam_mp | -589 | -134 | 放不下 |
| mp_magma | faction_multiteam_mp | -581 | 86 | 放不下 |
| mp_meltdown | faction_multiteam_mp | -575 | 104 | 放不下 |
| mp_la | faction_multiteam_mp | -573 | -20 | 放不下 |
| mp_mirage | faction_multiteam_mp | -568 | 121 | 放不下 |
| mp_hydro | faction_multiteam_mp | -560 | 221 | 放不下 |
| mp_downhill | faction_multiteam_snow_mp | -538 | 303 | 放不下 |
| mp_concert | faction_multiteam_mp | -528 | 52 | 放不下 |
| mp_nuketown_2020 | faction_multiteam_mp | -526 | 348 | 放不下 |
| mp_dockside | faction_multiteam_mp | -505 | 229 | 放不下 |
| mp_uplink | faction_multiteam_wet_mp | -471 | 258 | 放不下 |
| mp_express | faction_multiteam_mp | -453 | 320 | 放不下 |
| mp_raid | faction_multiteam_mp | -452 | 243 | 放不下 |
| mp_paintball | faction_multiteam_mp | -440 | 236 | 放不下 |
| mp_skate | faction_multiteam_mp | -376 | -45 | 放不下 |
| mp_socotra | faction_multiteam_mp | -366 | -114 | 放不下 |
| mp_hijacked | faction_multiteam_mp | -305 | 448 | 放不下 |
| mp_turbine | faction_multiteam_mp | -183 | 514 | 放不下 |
| mp_bridge | faction_multiteam_mp | -132 | 609 | 放不下 |
| mp_pod | faction_multiteam_mp | -97 | 509 | 放不下 |
| mp_carrier | faction_multiteam_mp | -51 | 583 | 放不下 |
| mp_dig | faction_multiteam_mp | 192 | 728 | 放得下 |
| mp_castaway | faction_multiteam_sand_mp | 302 | 869 | 放得下 |

## 4. 扩容 ×2 后（image 10752 / material 9984）

| 地图 | image 余量 ×2 | material 余量 ×2 | 结论 |
|---|---|---|---|
| mp_village | 4732 | 4931 | 放得下 |
| mp_frostbite | 4778 | 5215 | 放得下 |
| mp_vertigo | 4787 | 5163 | 放得下 |
| mp_takeoff | 4817 | 5155 | 放得下 |
| mp_nightclub | 4819 | 4990 | 放得下 |
| mp_drone | 4828 | 5182 | 放得下 |
| mp_slums | 4830 | 4884 | 放得下 |
| mp_magma | 4838 | 5104 | 放得下 |
| mp_overflow | 4840 | 4877 | 放得下 |
| mp_meltdown | 4844 | 5122 | 放得下 |
| mp_mirage | 4851 | 5139 | 放得下 |
| mp_studio | 4854 | 5309 | 放得下 |
| mp_la | 4872 | 5010 | 放得下 |
| mp_downhill | 4878 | 5315 | 放得下 |
| mp_hydro | 4886 | 5236 | 放得下 |
| mp_concert | 4903 | 5076 | 放得下 |
| mp_nuketown_2020 | 4905 | 5372 | 放得下 |
| mp_dockside | 4914 | 5247 | 放得下 |
| mp_uplink | 4945 | 5273 | 放得下 |
| mp_express | 4992 | 5350 | 放得下 |
| mp_raid | 4993 | 5273 | 放得下 |
| mp_paintball | 5005 | 5266 | 放得下 |
| mp_socotra | 5065 | 4910 | 放得下 |
| mp_skate | 5069 | 4985 | 放得下 |
| mp_hijacked | 5126 | 5472 | 放得下 |
| mp_turbine | 5248 | 5538 | 放得下 |
| mp_bridge | 5313 | 5639 | 放得下 |
| mp_pod | 5322 | 5527 | 放得下 |
| mp_carrier | 5368 | 5601 | 放得下 |
| mp_dig | 5638 | 5743 | 放得下 |
| mp_castaway | 5752 | 5886 | 放得下 |
