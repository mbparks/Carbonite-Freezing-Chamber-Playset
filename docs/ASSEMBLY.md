# Assembly route

[Project README](../README.md) · [Assembly](ASSEMBLY.md) · [Parts](PARTS.md) · [Gallery](GALLERY.md)

Follow **A01–A75** as the first-use sequence for the **R2 illustrated assembly**. The numeric prefixes in STL filenames are stable model identifiers, not assembly step numbers. A repeated design appears once in the catalog; its instruction identifies later uses.

The [112-page build plan](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf) contains the detailed instructions, hardware relationships, wiring and commissioning sequence. Read those sections before building. Download the PDF into a local viewer to use its page links and bookmarks.

## Parts and coordinates

There are **75 distinct STL designs**, **214 planned printed pieces** and **179 fixed printed placements** in the nominal CAD assembly. The remaining **35** are two fit coupons, one parking prop, eight optional angle brackets, seven adjustable switch brackets, five strikers and twelve wire clips. Their final use or position is determined during the physical build; unplaced control fittings do not eliminate the required control functions.

All dimensions and coordinates are in millimeters. **+X is right, +Y is rear, +Z is up**; the front is −Y. NE/NW/SW/SE refer to the model quadrants.

## Twelve-phase overview

| Phase | First-use callouts | Work | Individual part pages |
|---|---|---|---|
| [01](#phase-01-fit-checks-before-the-full-print) | A01–A03 | Fit checks before the full print | [p. 19](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=19)–21 |
| [02](#phase-02-base-platform-and-feet) | A04–A09 | Base platform and feet | [p. 22](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=22)–27 |
| [03](#phase-03-vertical-lift-and-motor-tower) | A10–A20 | Vertical lift and motor tower | [p. 28](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=28)–38 |
| [04](#phase-04-horizontal-shuttle-and-belt-drive) | A21–A26 | Horizontal shuttle and belt drive | [p. 39](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=39)–44 |
| [05](#phase-05-payload-trays-and-docking-trial) | A27–A29 | Payload trays and docking trial | [p. 45](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=45)–47 |
| [06](#phase-06-electronics-and-control-fittings) | A30–A35 | Electronics and control fittings | [p. 48](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=48)–53 |
| [07](#phase-07-deck-and-floor-lighting-on-the-bench) | A36–A46 | Deck and floor lighting on the bench | [p. 54](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=54)–64 |
| [08](#phase-08-wall-frame-and-deck-installation) | A47–A49 | Wall frame and deck installation | [p. 65](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=65)–67 |
| [09](#phase-09-rear-illuminated-stair-and-balcony) | A50–A58 | Rear illuminated stair and balcony | [p. 68](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=68)–76 |
| [10](#phase-10-overhead-machinery-hood) | A59–A70 | Overhead machinery hood | [p. 77](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=77)–88 |
| [11](#phase-11-console-and-clear-guard) | A71–A73 | Console and clear guard | [p. 89](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=89)–91 |
| [12](#phase-12-final-details-and-parked-display) | A74–A75 | Final details and parked display | [p. 92](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=92)–93 |

## Two access steps to plan for

**Deck installation, phase 08:** the closed deck holes cannot pass over the assembled upper Z bridge, coupling or motor cap. After the open-access alignment trial, disconnect power, remove both payload trays, lower and support the empty lift, then remove the motor/cap, the **entire coupling** and upper rod bridge. Clear switches, flags and harness attachments from the pass-throughs. Lower the prepared deck over the bare rods, posts and screw. Refit and realign the upper hardware, restore the coupling insertion depths, recalibrate any moved switches, and repeat full manual travel checks. See **A47–A49**, especially [p. 67](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=67).

**Claw installation, phase 12:** the top plate and lower jaws cannot pass through the closed bridge opening. Support the hood and bridge halves, temporarily remove one bridge half while preserving the shared bolt/strap/spacer stack, and seat the claw stem **laterally into the other half’s open semicircular notch**. Refit the second half around the stem, secure the two claw-plate bolts and shared outer stacks, then check hood-seam clamping. Reverse this supported procedure before removing the guard lid. See **A69, A70 and A74**, especially [p. 92](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=92).

## Phase 01: Fit checks before the full print

**A01–A03 · [p. 19](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=19) onward**

Print the coupons and first tray; confirm real hardware fits before committing to the enclosure.

**Before moving on:** The tray settles freely, actual rods and bearings fit without cracking, and measured corrections are local to the relevant interface. Keep the first Han tray for phase 05.

| Callout | Part | Detailed instruction |
|---|---|---|
| A01 | [Dock fit coupon](../fabrication/stl/00_dock_fit_coupon.stl) | [p. 19](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=19) |
| A02 | [Han figure tray](../fabrication/stl/40_han_figure_tray.stl) | [p. 20](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=20) |
| A03 | [Rod and bearing fit coupon](../fabrication/stl/00_bearing_fit_coupon.stl) | [p. 21](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=21) |

## Phase 02: Base platform and feet

**A04–A09 · [p. 22](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=22) onward**

Join four base quadrants with underside straps, then install and level the four main feet.

**Before moving on:** The base is flat, all underside heads and ends clear the table, and the remaining eight joint straps are reserved for the deck.

| Callout | Part | Detailed instruction |
|---|---|---|
| A04 | [Base quadrant - rear right](../fabrication/stl/04_base_NE.stl) | [p. 22](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=22) |
| A05 | [Base quadrant - rear left](../fabrication/stl/04_base_NW.stl) | [p. 23](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=23) |
| A06 | [Base quadrant - front left](../fabrication/stl/04_base_SW.stl) | [p. 24](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=24) |
| A07 | [Base quadrant - front right](../fabrication/stl/04_base_SE.stl) | [p. 25](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=25) |
| A08 | [Base and deck seam strap](../fabrication/stl/02_joint_strap.stl) | [p. 26](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=26) |
| A09 | [Base foot](../fabrication/stl/62_base_and_stair_foot.stl) | [p. 27](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=27) |

## Phase 03: Vertical lift and motor tower

**A10–A20 · [p. 28](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=28) onward**

Assemble the guides, thrust bearings, tower, yoke, lead screw and motor; verify manual vertical travel.

**Before moving on:** With power absent, the empty lift moves smoothly between bridge-bottom heights CLEAR 28, DOCK 43 and SHOW 178. Flush lower hardware does not steal the 15 mm release clearance.

| Callout | Part | Detailed instruction |
|---|---|---|
| A10 | [Lower Z guide-rod mount](../fabrication/stl/10_z_lower_rod_mount.stl) | [p. 28](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=28) |
| A11 | [Lower thrust-bearing stool](../fabrication/stl/11_thrust_stool.stl) | [p. 29](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=29) |
| A12 | [Stationary thrust support plate](../fabrication/stl/12_thrust_support_plate.stl) | [p. 30](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=30) |
| A13 | [Lower lift hard stop](../fabrication/stl/17_z_lower_hard_stop.stl) | [p. 31](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=31) |
| A14 | [Z motor-tower post half](../fabrication/stl/13_motor_tower_post_half.stl) | [p. 32](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=32) |
| A15 | [Z tower joint strap](../fabrication/stl/14_tower_joint_strap.stl) | [p. 33](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=33) |
| A16 | [Lift yoke and pickup arm](../fabrication/stl/18_lift_yoke.stl) | [p. 34](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=34) |
| A17 | [T8 nut adapter](../fabrication/stl/19_t8_nut_adapter.stl) | [p. 35](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=35) |
| A18 | [Tray pickup dowel](../fabrication/stl/20_pickup_dowel.stl) | [p. 36](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=36) |
| A19 | [Upper Z rod and radial-bearing bridge](../fabrication/stl/16_z_top_rod_bridge.stl) | [p. 37](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=37) |
| A20 | [Z motor mounting cap](../fabrication/stl/15_z_motor_mount.stl) | [p. 38](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=38) |

The upper bridge and motor/cap are fitted for the initial alignment trial, then temporarily removed when the deck is installed in phase 08. Keep the lift empty and supported throughout this step.

## Phase 04: Horizontal shuttle and belt drive

**A21–A26 · [p. 39](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=39) onward**

Assemble the two-rod shuttle and belt drive; verify the full index with the pickup clear.

**Before moving on:** With Z at CLEAR, the shuttle moves 110 mm, its rear dock gaps clear the lift neck, and the belt/clamps avoid both pulleys throughout travel.

| Callout | Part | Detailed instruction |
|---|---|---|
| A21 | [X guide-rod endstand](../fabrication/stl/30_x_dual_rod_endstand.stl) | [p. 39](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=39) |
| A22 | [Horizontal bearing clamp half](../fabrication/stl/31_x_lm8uu_clamp_half.stl) | [p. 40](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=40) |
| A23 | [Two-station exchange shuttle](../fabrication/stl/32_two_station_shuttle.stl) | [p. 41](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=41) |
| A24 | [X motor cradle](../fabrication/stl/34_x_motor_cradle.stl) | [p. 42](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=42) |
| A25 | [X belt idler pedestal](../fabrication/stl/35_x_idler_pedestal.stl) | [p. 43](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=43) |
| A26 | [Shuttle belt clamp cap](../fabrication/stl/33_belt_clamp_cap.stl) | [p. 44](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=44) |

## Phase 05: Payload trays and docking trial

**A27–A29 · [p. 45](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=45) onward**

Fit both payload interfaces and optional figure support; prove docking before adding real display loads.

**Before moving on:** Both empty trays dock and release under their own weight. After checking the prop fit, remove it and the action figure until commissioning reaches the loaded tests.

| Callout | Part | Detailed instruction |
|---|---|---|
| A27 | [Carbonite socket tray](../fabrication/stl/41_carbonite_tray.stl) | [p. 45](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=45) |
| A28 | [Optional figure back support](../fabrication/stl/42_figure_back_support.stl) | [p. 46](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=46) |
| A29 | [Stylized carbonite block](../fabrication/stl/70_scenery_carbonite_block_stylized.stl) | [p. 47](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=47) |

Revisit the **A02 Han tray**, printed during the coupon check. The first tray is reused; it is not an extra print.

## Phase 06: Electronics and control fittings

**A30–A35 · [p. 48](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=48) onward**

Mount the electronics, sensors and harness while open; reserve guard fittings for the final enclosure.

**Before moving on:** Both 110 x 72 x 50 mm equipment bays include real plugs and wire bends. Motion and guard-control functions are retained; no firmware is supplied and automatic movement remains disabled.

| Callout | Part | Detailed instruction |
|---|---|---|
| A30 | [Electronics tray standoff](../fabrication/stl/51_electronics_standoff.stl) | [p. 48](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=48) |
| A31 | [Slotted electronics mounting tray](../fabrication/stl/50_electronics_mounting_tray.stl) | [p. 49](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=49) |
| A32 | [Optional universal angle bracket](../fabrication/stl/03_m3_angle_bracket.stl) | [p. 50](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=50) |
| A33 | [Adjustable switch bracket](../fabrication/stl/52_adjustable_switch_bracket.stl) | [p. 51](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=51) |
| A34 | [Adjustable limit-switch striker](../fabrication/stl/53_limit_switch_striker.stl) | [p. 52](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=52) |
| A35 | [Fixed-frame wire clip](../fabrication/stl/54_wire_clip.stl) | [p. 53](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=53) |

## Phase 07: Deck and floor lighting on the bench

**A36–A46 · [p. 54](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=54) onward**

Prepare the deck, keyed diffusers, floor cups and collar on the bench with underside access.

**Before moving on:** The circular mouth is clear, diffuser keys seat without force, lights pass a separate low-voltage test, and no cup wiring hangs below z192. This bench-built deck is fitted in phase 08 after temporarily removing the upper Z bridge and motor cap.

| Callout | Part | Detailed instruction |
|---|---|---|
| A36 | [Deck quadrant - rear right](../fabrication/stl/05_deck_NE.stl) | [p. 54](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=54) |
| A37 | [Deck quadrant - rear left](../fabrication/stl/05_deck_NW.stl) | [p. 55](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=55) |
| A38 | [Deck quadrant - front left](../fabrication/stl/05_deck_SW.stl) | [p. 56](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=56) |
| A39 | [Deck quadrant - front right](../fabrication/stl/05_deck_SE.stl) | [p. 57](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=57) |
| A40 | [Keyed floor diffuser - rear right](../fabrication/stl/07_grille_diffuser_NE.stl) | [p. 58](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=58) |
| A41 | [Keyed floor diffuser - rear left](../fabrication/stl/07_grille_diffuser_NW.stl) | [p. 59](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=59) |
| A42 | [Keyed floor diffuser - front left](../fabrication/stl/07_grille_diffuser_SW.stl) | [p. 60](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=60) |
| A43 | [Keyed floor diffuser - front right](../fabrication/stl/07_grille_diffuser_SE.stl) | [p. 61](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=61) |
| A44 | [Floor LED cup and mixing standoffs](../fabrication/stl/06_led_window_cup.stl) | [p. 62](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=62) |
| A45 | [Pit collar - right half](../fabrication/stl/08_circular_pit_collar_right.stl) | [p. 63](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=63) |
| A46 | [Pit collar - left half](../fabrication/stl/08_circular_pit_collar_left.stl) | [p. 64](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=64) |

Use the **eight remaining A08 seam straps** reserved after the base assembly. Bench-assemble and test the underside lighting before installing the deck.

## Phase 08: Wall frame and deck installation

**A47–A49 · [p. 65](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=65) onward**

Fit walls; remove the upper Z bridge and motor cap, install the deck, then refit them.

**Before moving on:** The deck cannot pass over the installed upper Z bridge, coupling or motor cap. With power absent, lower and support the empty lift, disconnect the motor, remove the cap, entire coupling and upper bridge, then lower the deck over the bare rods/posts/screw. Refit, realign and repeat manual travel checks. Keep service panels removable.

| Callout | Part | Detailed instruction |
|---|---|---|
| A47 | [Front and rear wall panel](../fabrication/stl/01_wall_front_back.stl) | [p. 65](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=65) |
| A48 | [Left and right wall panel](../fabrication/stl/01_wall_sides.stl) | [p. 66](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=66) |
| A49 | [Clipped-corner wall panel](../fabrication/stl/01_wall_corners.stl) | [p. 67](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=67) |

## Phase 09: Rear illuminated stair and balcony

**A50–A58 · [p. 68](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=68) onward**

Prewire the stair and walkway, join them, then fit and level the rear legs and rails.

**Before moving on:** The walkway top is z300, the rear feet share the base table plane z-8, and lower rod hardware fits completely inside the foot recesses. Scenic rails are not the moving-pit guard.

| Callout | Part | Detailed instruction |
|---|---|---|
| A50 | [Rear illuminated stair](../fabrication/stl/70_scenery_rear_illuminated_stair.stl) | [p. 68](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=68) |
| A51 | [Stair-riser light diffuser](../fabrication/stl/70_scenery_stair_riser_diffuser.stl) | [p. 69](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=69) |
| A52 | [Raised rear balcony half](../fabrication/stl/70_scenery_rear_balcony_half.stl) | [p. 70](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=70) |
| A53 | [Balcony fascia light diffuser](../fabrication/stl/70_scenery_balcony_fascia_diffuser.stl) | [p. 71](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=71) |
| A54 | [Balcony centre-seam strap](../fabrication/stl/70_scenery_balcony_join_strap.stl) | [p. 72](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=72) |
| A55 | [Stepped stair-to-balcony connector](../fabrication/stl/70_scenery_stair_balcony_join.stl) | [p. 73](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=73) |
| A56 | [Rear balcony support foot](../fabrication/stl/70_scenery_rear_leg_foot.stl) | [p. 74](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=74) |
| A57 | [Rear support-leg half](../fabrication/stl/70_scenery_rear_leg_half.stl) | [p. 75](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=75) |
| A58 | [Rear triple-rail section](../fabrication/stl/70_scenery_balcony_triple_rail.stl) | [p. 76](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=76) |

## Phase 10: Overhead machinery hood

**A59–A70 · [p. 77](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=77) onward**

Install tubular piers, assemble and prewire the hood, then add fixed machinery and the high bridge.

**Before moving on:** The open wire trough and bolted joints remain serviceable. Hanging scenery stays outside the guard and moving envelopes; the hood is carried by its supports, not by the payload mechanism.

| Callout | Part | Detailed instruction |
|---|---|---|
| A59 | [Tubular hood support pier](../fabrication/stl/70_scenery_tubular_hood_pier.stl) | [p. 77](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=77) |
| A60 | [Machinery hood - rear-right quadrant](../fabrication/stl/70_scenery_hood_quadrant_NE.stl) | [p. 78](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=78) |
| A61 | [Machinery hood - rear-left quadrant](../fabrication/stl/70_scenery_hood_quadrant_NW.stl) | [p. 79](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=79) |
| A62 | [Machinery hood - front-left quadrant](../fabrication/stl/70_scenery_hood_quadrant_SW.stl) | [p. 80](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=80) |
| A63 | [Machinery hood - front-right quadrant](../fabrication/stl/70_scenery_hood_quadrant_SE.stl) | [p. 81](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=81) |
| A64 | [Hood underside seam strap](../fabrication/stl/70_scenery_hood_seam_strap.stl) | [p. 82](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=82) |
| A65 | [Hood downlight diffuser disc](../fabrication/stl/70_scenery_hood_downlight_diffuser.stl) | [p. 83](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=83) |
| A66 | [Hanging machinery canister](../fabrication/stl/70_scenery_hanging_tool_canister.stl) | [p. 84](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=84) |
| A67 | [Fixed hanging hose loop](../fabrication/stl/70_scenery_hanging_hose_loop.stl) | [p. 85](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=85) |
| A68 | [High-bridge standoff](../fabrication/stl/70_scenery_claw_bridge_standoff.stl) | [p. 86](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=86) |
| A69 | [High claw bridge - left half](../fabrication/stl/70_scenery_claw_bridge_left.stl) | [p. 87](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=87) |
| A70 | [High claw bridge - right half](../fabrication/stl/70_scenery_claw_bridge_right.stl) | [p. 88](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=88) |

The two bridge halves also participate in the final static-claw fitting. Preserve their shared long-bolt and spacer stacks so one half can be temporarily removed for lateral stem capture in phase 12.

## Phase 11: Console and clear guard

**A71–A73 · [p. 89](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=89) onward**

Mount the console, measure and fit clear panels, then secure the lid and verify real interlocks.

**Before moving on:** The guard and mechanism cover prevent access during automatic operation. Opening either guard removes the hardware permission to move; closing it must not restart a sequence.

| Callout | Part | Detailed instruction |
|---|---|---|
| A71 | [Control-console scenery](../fabrication/stl/70_scenery_control_console.stl) | [p. 89](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=89) |
| A72 | [Clear guard corner post](../fabrication/stl/55_clear_guard_corner.stl) | [p. 90](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=90) |
| A73 | [Clear guard lid frame](../fabrication/stl/56_clear_guard_lid_frame.stl) | [p. 91](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=91) |

## Phase 12: Final details and parked display

**A74–A75 · [p. 92](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=92) onward**

Fit the optional static claw after checking lid clearance; label and store the removable display prop.

**Before moving on:** The claw is static and clears the closed lid. The parking prop is removed before any motion. The finished build remains uncommissioned until the documented physical and firmware checks are passed.

| Callout | Part | Detailed instruction |
|---|---|---|
| A74 | [Optional retracted static claw](../fabrication/stl/70_scenery_retracted_claw_static.stl) | [p. 92](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=92) |
| A75 | [Removable parked-display prop](../fabrication/stl/21_manual_parking_bar.stl) | [p. 93](../drawings/Carbon-Freezing-Chamber-Build-Plan-R2.pdf#page=93) |

## Commissioning

The supplied design defines the motor, lighting and microcontroller spaces and the proposed motion sequence. **Controller firmware is not supplied.** Follow the [commissioning checklist](../setup/commissioning-acceptance.txt) and the build plan’s electronics, interlock and acceptance sections before automatic movement. The illustrated views describe a prototype; physical fits, actual hardware, printed strength and powered operation remain to be verified.

The [machine-readable sequence](../source/assembly_sequence.json) and [assembly-order CSV](../setup/assembly-order.csv) are the source for this route.
