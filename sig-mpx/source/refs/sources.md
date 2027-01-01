# SIG MPX Gen 2 (9 mm) reference sources

Collected 2026-12-30. Everything here is third-party copyrighted material kept for private reference only. It must not be redistributed or shipped in `assets/` or `web/`.

Status key: **CONFIRMED** = stated by SIG SAUER in a primary document or current product page. **SECONDARY** = stated by press or a retailer, not by SIG. **UNCONFIRMED** = sources conflict or no source found; treat as an estimate.

## 1. Files and where they came from

### refs/manuals/
| File | Source | Notes |
|---|---|---|
| `operators-manual-mpx-1811295-01-rev03-lr.pdf` | https://www.sigsauer.com/media/sigsauer/resources/operators-manual-mpx-1811295-01-rev03-lr.pdf | SIG MPX Operator's Manual, P/N 1811295-01 Rev 03, ©2022, 112 pages. Primary source. Covers MPX, MPX-K and MPX PCC with M-LOK handguards. |
| `MPX.pdf` | https://www.sigsauer.com/pub/media/sigsauer/resources/MPX.pdf | Older SIG MPX manual, 88 pages. Not yet read in detail. |

Not obtained: Rev 07 of the same manual (`OPERATORS_MANUAL_MPX_1811295-01_REV07_WEB_UPDATE.pdf`) returned HTTP 403 to a scripted download. The SIG MPX Technical Armorer's Manual (referenced on manual p.36) is not public.

### refs/manual_pages/ (49 PNGs at 170 dpi) and refs/profiles/ (7 PNGs at 500 dpi)
Rendered from the Rev 03 manual. Page numbers are the manual's own.
- p.25 line-art right profiles of MPX PCC, MPX (8 in) and MPX-K. p.26 right and left profiles with numbered controls.
- p.28–33 groups: charging handle, carriage assembly (labelled op rod, cam pin, recoil spring, spring plate, spring guide rod, bolt, bolt carrier, firing pin retaining pin, extractor), barrel assembly (barrel extension, piston, gas plug, gas block, flash hider), handguard and link, lower receiver.
- p.48–51 folding, adjustable stock and PCB operation. p.52–67 field strip, handguard, barrel, gas plug and piston removal. p.70–75 cleaning and lubrication points. p.81–86 carriage reassembly. p.92–93 function check.
- p.96–101 exploded parts diagrams and parts lists for upper (16 items) and lower (4 items).

### refs/text/manual_rev03_extracted.txt
Full text of the Rev 03 manual extracted with PyMuPDF.

### refs/photos/sig_official/ (52 JPEGs, mostly 1000×700)
From sigsauer.com product pages, fetched 2026-12-30. URL pattern `https://www.sigsauer.com/media/catalog/product/<a>/<b>/<file>` or `/media/sigsauer/gallery/<file>`.
| Files | Product page | Shows |
|---|---|---|
| `rmpx-4b-9-35-sbr-*`, `RMPX-4B-9-35-SBR-FEATURE-*`, `MPX-SBR-Gallery-*` | /sig-mpx-sbr.html | Current MPX SBR (4.5 in, minimalist folding stock), left and right profiles, close-ups of trigger, selector, markings, handguard |
| `mpx-k*.jpg` | /sig-mpx-k.html | MPX K pistol, left, right, 3/4 views |
| `rmpx-16b-9-35-*` | /sig-mpx-pcc.html | MPX PCC 16 in, left, right, 3/4, stock folded and extended |
| `calx-mpx-8b-9-g2-gen-web-{1,2,3}`, `calx-mpx-8b-9-g1_1`, `calx-mpx-4b-9-g1_1` | /sig-mpx-g2-8-barrel-9mm.html, /sig-mpx-g2-4-barrel-9mm.html | Gen 2 8 in barrel assembly with gas block, barrel extension and A2-style flash hider |
| `kit-mpx-upper-right-web` | /upper-receiver-assy-mpx-semi-dust-cover-ejector-barrel-clamp-hardware.html | Stripped upper receiver, right side, 1904×650 |
| `hgrd-mpx-4in-mlok-blk` | /handguard-sigmpx-aluminum-4-inch-mlok-blk.html | 4 in M-LOK handguard alone |
| `8901416-gen-web-{1..5}` | /sig-sauer-telescoping-folding-stock-mcx-mpx-blk-1.html | Telescoping/folding stock, both sides, extended, buttpad |
| `stock-x-collapsible-blk-web-med-{1..5}` | /collapsing-telescoping-stock-mcx-mpx.html | Older collapsible (MP5-style twin rod) stock |
| `8900807-med-web-1` | /mcx-mpx-stock-hinge-assembly-1913-interface.html | Stock hinge, 1913 interface |
| `8901025-gen-web-*` | /sig-sauer-mpx-35-round-magazine.html | Current 35-round magazine, sides, front, floorplate |
| `8900828-gen-web-*` | /sig-sauer-mpx-20-round-magazine.html | 20-round magazine |
| `mpx-k-sportline-*`, `MPX-K-SPORTLINE-*`, `MPX-K-Sportline-M-LOK` | /mpx-k-sportline.html | **Airsoft replica.** Useful for angles only. Not evidence for real dimensions or markings. |

Not obtained: the 8 in M-LOK handguard page (/handguard-sigmpx-aluminum-8-inch-mlok-blk.html) returned a bot challenge. Not bypassed.

### refs/photos/athlon_2017/ (20 JPEGs, 684×384, watermarked)
https://athlonoutdoors.com/article/sig-mpx/ ("Sweet Sig MPX", Athlon Outdoors / Tactical-Life). KeyMod-era Gen 2 carbine. Includes lower receiver interior with hammer and trigger group (00024, 00026), handguard removed showing barrel clamp (00029, 00030), left receiver markings and controls (00041, 00055).

### refs/photos/recoil_2015/ (4 JPEGs, 1260×840, watermarked)
https://www.recoilweb.com/preview-sig-sauer-mpx-next-gen-sub-gun-73315.html (Recoil issue 21, Iain Harrison). Gen 1 guns. Useful for the collapsible stock and overall form only.

### refs/photos/sadj/ (2 JPEGs)
https://sadefensejournal.com/the-sig-sauer-mpx/ (Small Arms Defense Journal). `mpx-05.jpg` is a field-strip layout of all groups. Three other images on the page returned 404.

### refs/photos/mgw_parts/ (7 JPEGs, 1500×1500)
https://www.midwestgunworks.com/sig-sauer-mpx/parts.html, image path `/mm5/graphics/00000001/<file>`.
`KIT-MPX-CARRIER-FR-2` (carrier, recoil spring and guide rod assembly, buffers), `PKIT-MPX-9-SEMI` (spare-parts kit: hammer, springs, pins, extractor parts), `KIT-MCX-MAG-RELEASE`, `calx-mpx-8b-9-g2-m`, `CALX-MPX-6B-9-G2`, `MPX-9-T-KM-SBR` (8 in KeyMod SBR, collapsible stock), `MPX-P-9-KM-PSB`.

### refs/photos/commons/
`SIG_MPX.jpg` — https://commons.wikimedia.org/wiki/File:SIG%CC%A0MPX.jpg, CC BY 2.0. MPX-K display gun with suppressor. Trade-show photo.

### refs/pages/ (saved HTML)
Athlon, SADJ, Recoil, Modern Firearms (https://modernfirearms.net/en/submachine-guns/u-s-a-submachine-guns/sig-sauer-mpx-eng/), Soldier Systems Gen 1 vs Gen 2 note (https://soldiersystems.net/2016/01/05/sig-sauer-mpx-faq-gen-1-vs-gen-2/), Wikipedia wikitext for "SIG MPX" (https://en.wikipedia.org/wiki/SIG_MPX).

## 2. Facts and their status

### Configuration and generation
| Fact | Status | Source |
|---|---|---|
| Gas operated, short-stroke piston, closed rotating bolt, 9×19 mm | CONFIRMED | Manual §2.1.1 |
| Semi-auto and select-fire variants; selector positions SAFE / SEMI / AUTO | CONFIRMED | Manual §3.2 |
| Ambidextrous selector, magazine catch and charging handle; bolt catch on left, bolt release on right | CONFIRMED | Manual §2.1.1, p.26–27 |
| Aluminium handguard, 1913 rail at 12 o'clock, M-LOK at 3, 6 and 9 o'clock | CONFIRMED | Manual §2.1.1 (Rev 03, 2022) |
| Gen 2 differs from Gen 1 by the multi-calibre upper receiver | SECONDARY | Soldier Systems summary of SIG's FAQ video, Jan 2016 |
| Gen 2 first shipped with a **KeyMod** handguard; M-LOK came later | SECONDARY | IMFDB talk page, Athlon 2017 review, retailer SKUs ending `-KM` |
| SIG still sells barrels labelled "MPX G2" alongside M-LOK handguards, so current M-LOK guns use Gen 2 architecture | CONFIRMED (inference from SIG part listings) | sigsauer.com part pages |
| Exact year M-LOK replaced KeyMod | UNCONFIRMED | Sources disagree |
| Barrel lengths offered: 4.5, 6.5, 8, 16 in | CONFIRMED for 4.5, 8, 16 (manual p.97–99); 6.5 SECONDARY | |

### Dimensions
| Fact | Status | Source |
|---|---|---|
| Current MPX SBR (4.5 in barrel, minimalist folding stock): overall 23 in, folded 15.1 in, width 2.4 in, height 8 in, 4.3 lb with magazine | CONFIRMED | sigsauer.com/sig-mpx-sbr.html spec table |
| Twist 1:10, thread M13.5×1 mm, cold hammer forged barrel | CONFIRMED | Same spec table |
| Thread is left-hand | SECONDARY | Recoil |
| 6 lands and grooves, right-hand twist, nitride finish | SECONDARY | SADJ |
| Overall length of the 8 in gun with telescoping/folding stock | UNCONFIRMED | Figures range 22.8–26.5 in extended across retailers; Wikipedia gives 425/610 mm without naming the variant |
| Weight of the 8 in gun | UNCONFIRMED | 5.2 to 6.5 lb across sources |
| Width 2.4 in and height 8 in for the 8 in gun | UNCONFIRMED but likely | Same receiver and grip as the SBR; height depends on magazine |
| 30-round Gen 2 magazine 1.75 × 3.10 × 10.10 in | UNCONFIRMED | Single retailer packaging figure, may be box size |
| Cyclic rate 850 rpm | SECONDARY | Wikipedia citing a 2014 SIG brochure (dead link), Modern Firearms |
| Receiver, handguard, bolt carrier, magazine well, pin positions and every internal dimension | UNCONFIRMED | No dimensioned drawing is public. Must be scaled from photos. |

Scaling anchors that are real standards and can be trusted: MIL-STD-1913 rail (slot pitch 10.008 mm, slot width 5.23 mm, rail width 21.2 mm), M-LOK slot (32 mm long, 7 mm wide, 8 mm between slots on 40 mm pitch), 9×19 mm cartridge (CIP: case length 19.15 mm, overall 29.69 mm max, rim 9.96 mm), barrel length 8.0 in (203.2 mm), thread M13.5×1.

### Mechanism
| Fact | Status | Source |
|---|---|---|
| Eight-step cycle: feeding, chambering, locking, firing, unlocking, extraction, ejection, cocking | CONFIRMED | Manual §2.5 |
| Bolt rotates to the left to lock, driven by a cam pin in a carrier cam slot; carrier stops on the rear face of the barrel extension | CONFIRMED | Manual §2.5 |
| Gas port → gas block → gas plug regulates → piston → operating rod → carrier | CONFIRMED | Manual §2.5 |
| Fixed ejector; extractor on the right side of the bolt; ejection to the right | CONFIRMED | Manual §2.5 |
| Carrier overrides and cocks the hammer | CONFIRMED | Manual §2.5 |
| Twin recoil springs on guide rods above the carrier, with op rod and spring plate; no buffer tube | CONFIRMED | Manual p.29, parts diagram p.96 |
| Firing pin with spring, retained by a pin at the rear of the carrier | CONFIRMED | Manual p.97 items 2 and 8 |
| Barrel held by a barrel clamp and two Torx screws; handguard retained by the pivot pin | CONFIRMED (clamp, screws: manual p.96–97); SECONDARY (pivot pin retention, 40 in-lb) | Athlon, Recoil |
| Bolt has an enlarged bottom feed lug plus four locking lugs | SECONDARY | Recoil |
| Steel inserts in the upper at the cam pin track and charging handle latch points; polymer buffer for the carrier | SECONDARY | Recoil, SADJ |
| Gas plug and piston each use a one-piece gas ring | SECONDARY | Recoil |
| Spring-loaded tensioning pin in the lower behind the trigger group | SECONDARY | Athlon |
| Lower is 7075-T6 forging, upper is 6061-T6 extrusion | SECONDARY | SADJ (upper stated for the MCX, implied for MPX) |
| Magazine developed with Lancer: translucent polymer body, steel feed lips | SECONDARY | SADJ, GunMag Warehouse |
| Last-round bolt hold-open exists | SECONDARY | Recoil. The manual describes manual bolt lock but does not describe the follower-actuated hold-open. |
| Trigger: Timney single stage, flat, on current guns | CONFIRMED | sigsauer.com spec table |
| Shape and pivots of hammer, disconnector, sear, auto sear; bolt catch linkage; ejector shape; dust cover spring and detent; magazine follower and spring geometry; lug angles; cam path angle; piston stroke; carrier travel | UNCONFIRMED | Only visible partially in photos and manual illustrations. Will be modelled as visually plausible estimates. |

## 3. Coverage gaps
1. No true orthographic top, bottom, muzzle-on or rear views of the real gun.
2. No high-resolution studio photo of the exact target configuration (8 in M-LOK, telescoping/folding stock). Best profile is the vector line art on manual p.25–26. The photographed current SBR is the 4.5 in gun.
3. Internals are documented by manual illustrations and a few low-resolution press photos. No close-ups of the bolt face, lugs, ejector, hammer and trigger group in isolation, or the inside of the dust cover.
4. Markings: receiver engravings are legible in `RMPX-4B-9-35-SBR-FEATURE-2.jpg` and Athlon 00041/00055 but not at a resolution that allows exact font or size matching.
5. Finish: only studio-lit product photos. No worn or used example was collected for wear reference.
6. IMFDB, The Gun Zone, GunMag Warehouse and The Firearm Blog refused scripted access and were not collected.
7. SIG's parts-picker page (interactive exploded diagrams) was not opened.

## 4. Trademark note
The manual's back page states SIG's marks may not be used without the owner's written consent. Roll marks and logos will be authored as a separate, swappable decal set with a generic default.
