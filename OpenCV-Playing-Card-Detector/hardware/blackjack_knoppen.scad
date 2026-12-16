// =====================================================================
//  Blackjack knoppen: grote HIT / STAND kap + behuizing
//  voor kleine momentary drukknopjes (rode knop, schroefdraad + moer)
// =====================================================================
//
//  Opbouw per knop:
//    1. BEHUIZING  - BAK (bodem + wanden) en DEKSEL (bovenplaat + geleidering).
//                    In het midden van de bak staat een HOUDER: een blokje
//                    met een sleuf aan de achterkant. Het knopje schuif je
//                    met de schroefdraad in de sleuf, moer erop, vast.
//                    Daarna deksel erop; het knopje steekt door het gat.
//    2. KAP        - grote paddenstoelkap die op het rode knopje klemt.
//                    De rok van de kap glijdt in de geleidering, zodat de
//                    knop niet wiebelt als je op de rand drukt.
//
//  Kies wat je wilt renderen/exporteren met 'deel' hieronder,
//  druk F6 (render) en dan F7 (export STL).
//
//  >>> MEET JE KNOPJE EERST NA MET EEN SCHUIFMAAT <<<
//  en pas de waarden onder "KNOPJE AFMETINGEN" aan.
// =====================================================================

/* [Wat renderen] */
// "alles" = overzicht, "kap" / "behuizing" = één onderdeel om te printen
deel = "alles"; // [alles, kap, deksel, bak, doorsnede]
// Tekst op de kap
label = "HIT"; // [HIT, STAND]

/* [KNOPJE AFMETINGEN - meten!] */
// Diameter van het rode knopje (plunger) - specs allekabels: 6 mm
knop_d = 6.0;
// Hoogte van de bovenkant rode knop boven de bovenkant van de houder (moer vast, knop NIET ingedrukt)
knop_top = 9.0;
// Hoe ver de kap over het rode knopje schuift
knop_grip = 3.5;
// Schroefdraad van het knopje (moer is M6)
draad_d = 6.0;
// Speling in de sleuf van de houder
sleuf_speling = 0.4;
// Moer: maat over de hoeken (+ ruimte), bepaalt het gat in het deksel
moer_d = 12;
// Indrukweg van het knopje
slag = 1.5;
// Speling voor klemming op het rode knopje (kleiner = strakker)
klem_speling = 0.15;

/* [Kap] */
// Geleiderok onder de kap (alleen nuttig met de geprinte behuizing).
// false = losse kap die je alleen op het knopje drukt.
met_rok = true;
kap_d = 50;          // grote diameter voor de spelers
kap_dikte = 3;       // dikte van de bovenkant
kap_bol = 1.5;       // extra bolling bovenop
rok_d = 38;          // buitendiameter van de geleiderok
rok_wand = 1.6;
tekst_diepte = 1.0;  // gravering, overal even diep (volgt de bolling)
// Tekst wordt automatisch geschaald naar deze breedte (deel van kap_d),
// zodat hij altijd binnen de kap valt, welk lettertype er ook gebruikt wordt.
tekst_breedte_hit = 0.50;
tekst_breedte_stand = 0.64;

/* [Behuizing] */
huis_b = 64;          // breedte/diepte van het kastje
huis_h = 28;          // hoogte onder de bovenplaat (ruimte voor knopje + draden)
plaat_dikte = 2.0;
wand = 3.0;
hoek_r = 6;
geleider_speling = 0.5; // radiale speling tussen rok en geleidering
kabel_b = 8;          // kabelsleuf
kabel_h = 6;

/* [Houder voor het knopje] */
houder_b = 20;        // buitenmaat houder (breed x diep)
houder_wand = 2.5;
houder_plaat = 2.5;   // dikte bovenplaatje waar de moer op klemt

$fn = 96;
eps = 0.01;

// ---------- afgeleide maten ----------
geleider_id = rok_d + 2*geleider_speling;
geleider_od = geleider_id + 2*wand;
// houder-bovenkant zit direct onder het deksel; moer zit dus in het deksel-gat
knop_z = knop_top - plaat_dikte;         // bovenkant rode knop t.o.v. bovenkant deksel
// onderkant rok moet ruim boven de plaat blijven, ook ingedrukt
rok_onder = slag + 1.5;                  // z t.o.v. bovenplaat
rok_len   = knop_z - rok_onder;          // vanaf onderkant kapschijf
// geleidering mag de kap niet raken als hij ingedrukt is
geleider_h = knop_z - slag - 1.0;

assert(rok_len > 2, "knop_top te klein: rok wordt te kort");
assert(knop_z - knop_grip > slag + 1, "kap-naaf komt te dicht bij de moer");

// =====================================================================
//  KAP  (geprint ondersteboven: bovenkant op het bed, geen support nodig)
// =====================================================================
// bovenkant van de kap: schijf met afgeronde rand + lichte bolling
module kap_bovenkant() {
    hull() {
        translate([0,0,kap_dikte - 1])
            rotate_extrude() translate([kap_d/2 - 1, 0]) circle(r = 1, $fn = 32);
        cylinder(d = kap_d, h = 0.01);
    }
    translate([0,0,kap_dikte - eps])
        scale([1,1,kap_bol/(kap_d/2 - 2)])
            intersection() {
                sphere(r = kap_d/2 - 2);
                cylinder(r = kap_d/2, h = kap_d);
            }
}

// tekst in 2D, geschaald zodat hij altijd past
module kap_tekst_2d(tekst) {
    b = kap_d * ((tekst == "HIT") ? tekst_breedte_hit : tekst_breedte_stand);
    resize([b, 0], auto = true)
        text(tekst, size = 10, font = "Liberation Sans:style=Bold",
             halign = "center", valign = "center");
}

module kap(tekst = label) {
    difference() {
        union() {
            kap_bovenkant();
            // geleiderok
            if (met_rok) translate([0,0,-rok_len])
                difference() {
                    cylinder(d = rok_d, h = rok_len + eps);
                    translate([0,0,-eps]) cylinder(d = rok_d - 2*rok_wand, h = rok_len + 3*eps);
                }
            // naaf die op het rode knopje klemt
            translate([0,0,-knop_grip])
                cylinder(d = knop_d + 4, h = knop_grip + eps);
            // ribben tussen naaf en rok (stijfheid)
            // (zonder rok: kortere ribben die schuin aflopen, printen zonder support)
            for (a = [0:90:359]) rotate(a)
                if (met_rok)
                    translate([knop_d/2 + 1, -0.8, -min(knop_grip, rok_len)])
                        cube([rok_d/2 - knop_d/2 - 1.5, 1.6, min(knop_grip, rok_len) + eps]);
                else
                    hull() {
                        translate([knop_d/2 + 1, -0.8, -knop_grip]) cube([0.1, 1.6, knop_grip + eps]);
                        translate([knop_d/2 + 1 + 2*knop_grip, -0.8, -eps]) cube([0.1, 1.6, eps]);
                    }
        }
        // gat voor rode knopje (met kleine inloopschuinte)
        translate([0,0,-knop_grip - eps])
            cylinder(d = knop_d + 2*klem_speling, h = knop_grip + eps);
        translate([0,0,-knop_grip - eps])
            cylinder(d1 = knop_d + 1.2, d2 = knop_d + 2*klem_speling, h = 0.6);
        // gegraveerde tekst: volgt de bolling, dus overal tekst_diepte diep
        difference() {
            translate([0,0,1])
                linear_extrude(kap_dikte + kap_bol + 1)
                    kap_tekst_2d(tekst);
            translate([0,0,-tekst_diepte]) kap_bovenkant();
        }
    }
}

// =====================================================================
//  BEHUIZING  (geprint met bovenplaat op het bed, open onderkant omhoog)
// =====================================================================
module afgeronde_box(b, h, r) {
    linear_extrude(h)
        offset(r) square(b - 2*r, center = true);
}

deksel_b = huis_b - wand;          // deksel valt in een sponning van halve wanddikte
deksel_r = max(hoek_r - wand/2, 0.5);
bodem = 2;

// DEKSEL: bovenplaat + geleidering. Bovenkant plaat op z=0.
// Print zoals hij staat (plaat op het bed, ring omhoog) -> geen support.
module deksel() {
    difference() {
        union() {
            translate([0,0,-plaat_dikte]) afgeronde_box(deksel_b - 0.3, plaat_dikte, deksel_r);
            cylinder(d = geleider_od, h = geleider_h);
        }
        translate([0,0,eps]) cylinder(d = geleider_id, h = geleider_h + 1);
        // gat waar het knopje + moer doorheen steken
        translate([0,0,-plaat_dikte - 1]) cylinder(d = moer_d, h = plaat_dikte + 2);
    }
}

// HOUDER: blokje midden in de bak. Bovenplaatje met een sleuf naar achteren
// (kabelkant); het knopje schuif je erin en zet je vast met zijn moer.
// Bovenkant houder = onderkant deksel, dus het deksel drukt er ook op.
module houder() {
    h = huis_h - bodem - plaat_dikte;          // van bodem tot onder het deksel
    sleuf = draad_d + sleuf_speling;
    translate([0,0,-huis_h + bodem - eps])
    difference() {
        translate([-houder_b/2, -houder_b/2, 0]) cube([houder_b, houder_b, h + eps]);
        // holle binnenkant, achterkant (+y) helemaal open
        translate([-(houder_b/2 - houder_wand), -(houder_b/2 - houder_wand), -1])
            cube([houder_b - 2*houder_wand, houder_b, h - houder_plaat + 1]);
        // sleuf in het bovenplaatje: van het midden naar achteren
        translate([0,0,h - houder_plaat - 1]) {
            cylinder(d = sleuf, h = houder_plaat + 2);
            translate([-sleuf/2, 0, 0]) cube([sleuf, houder_b, houder_plaat + 2]);
        }
    }
}

// BAK: bodem + wanden, open bovenkant met sponning voor het deksel.
// Print rechtop (bodem op het bed).
module bak() {
    difference() {
        translate([0,0,-huis_h]) afgeronde_box(huis_b, huis_h, hoek_r);
        // holle binnenkant
        translate([0,0,-huis_h + bodem])
            afgeronde_box(huis_b - 2*wand, huis_h, max(hoek_r - wand, 0.5));
        // sponning voor deksel
        translate([0,0,-plaat_dikte])
            afgeronde_box(deksel_b, plaat_dikte + 1, deksel_r);
        // kabelsleuf aan de achterkant (onderrand, boven de bodem)
        translate([0, huis_b/2 - wand/2, -huis_h + bodem + kabel_h/2])
            cube([kabel_b, wand + 2, kabel_h], center = true);
    }
    houder();
}

module behuizing() { bak(); deksel(); }

// =====================================================================
//  WEERGAVE
// =====================================================================
module samengesteld(tekst) {
    color("dimgray") behuizing();
    color(tekst == "HIT" ? "limegreen" : "orangered")
        translate([0,0,knop_z]) kap(tekst);
}

if (deel == "kap") {
    // ondersteboven om te printen
    rotate([180,0,0]) translate([0,0,-(kap_dikte + kap_bol)]) kap(label);
} else if (deel == "deksel") {
    translate([0,0,plaat_dikte]) deksel();
} else if (deel == "bak") {
    translate([0,0,huis_h]) bak();
} else if (deel == "doorsnede") {
    difference() {
        samengesteld(label);
        translate([0,-100,-100]) cube(200);
    }
} else {
    samengesteld("HIT");
    translate([huis_b + 15, 0, 0]) samengesteld("STAND");
}
