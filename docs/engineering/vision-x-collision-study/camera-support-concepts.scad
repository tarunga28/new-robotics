// Preliminary concept geometry, NOT a printable or verified design.
// Separate from production assembly and existing 22 export targets.
// box_width, sphere_radius and gap are design exploration parameters in mm.
// Mast segmentation, fixings, foundation and wiring are deliberately unresolved.
use <../../../robot/cad/electronics/camera_mount.scad>
concept = "A"; // A = rear mast, B = two-post overhead, C = braced side mast
sphere_radius = 365.593; // replace with result from analyze_workspace_envelope.py
pivot_z = 110;
gap = 50; // exploratory geometric allowance, not a physical tolerance
box_width = 18;
post_height = pivot_z + sphere_radius + gap + 50;
offset = sphere_radius + gap + 50;

module post(x, y) {
    translate([x-box_width/2,y-box_width/2,-8])
        cube([box_width, box_width, post_height+8]);
}
module top_bar(x, y, length_x, length_y) {
    translate([x,y,post_height]) cube([length_x,length_y,box_width]);
}
module bracket(x,y) {
    translate([x,y,post_height+box_width]) rotate([0,35,90]) camera_mount();
}
if (concept == "A") {
    // Independently anchored rear post and short inward cantilever.
    post(-offset, 0);
    top_bar(-offset, -box_width/2, 50, box_width);
    bracket(-offset+50, 0);
} else if (concept == "B") {
    // Two independent side foundations and high crossbar, camera overhead.
    post(0, -offset); post(0, offset);
    top_bar(-box_width/2, -offset, box_width, 2*offset);
    bracket(0, 0);
} else if (concept == "C") {
    // Outboard side post with external foot/diagonal buttress; angled bracket.
    post(-offset, 0);
    hull() {
        translate([-offset-box_width/2, -box_width/2, -8]) cube([box_width,box_width,box_width]);
        translate([-offset-100, -box_width/2, -8]) cube([box_width,box_width,box_width]);
        translate([-offset-box_width/2, -box_width/2, post_height/2]) cube([box_width,box_width,box_width]);
    }
    top_bar(-offset-box_width/2, 0, box_width, 60);
    bracket(-offset, 60);
} else { assert(false, "Invalid concept"); }
