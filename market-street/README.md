# Market street

A rooftop garden market on top of a colossal building, modelled and shaded entirely in code with [Blood and Bloodshot](https://github.com/anomalyco/bloodshot). It is the street the [Sakura robot](../sakura-robot) runs through in the [playable demo](demo).

![The street](renders/street.jpg)
![A walk round](renders/walk_round.jpg)

Every prop is its own hand-written builder, using the same recipe as the robot: bevelled and carved geometry, paint, primer, bare material and grime layered per vertex, tiled normal and roughness maps, and worn printed markings.

- [`demo`](demo): a playable third-person WebGL demo with the Sakura robot. How to run it is in its README.
- [`source`](source): the Blood program that builds and renders the street. Build steps are in its README.
- [`renders`](renders): preview stills, and [18 views with painted shadows](renders/painted).

![All views with painted shadows](renders/painted/all.jpg)
