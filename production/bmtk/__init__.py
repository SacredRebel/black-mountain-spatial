"""Black Mountain Blender production toolkit. Modules import bpy and run inside Blender.

scene       collections, world-space geometry, metric scale, floor areas
integrity   mesh integrity, floating objects, intersections, cameras, routes, materials
geometry    curved walls, spline roofs, windows/doors, stairs, slabs
materials   PBR materials, assignment, real-world texture scale, clay override
lighting    sun/sky presets (golden hour, night, overcast, midday)
vegetation  deterministic Poisson-disc instancing
cameras     eye-level, two-point, aerial orbit, orthographic documentation cameras
furniture   placement validation against floors and walls
render      quality levels, view presets, provenance sidecars
walk        walkthrough cameras, per-frame geometric validation, resumable frames
docs        plan/section slicing to SVG and measured schedules
exporting   glTF export with measured bounds
"""
