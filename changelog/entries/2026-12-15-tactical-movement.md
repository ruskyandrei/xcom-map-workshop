### Find directed routes and nearby stops

[Movement](../../tools/viewer/web/tactical_movement.js) shows the cost and actions of a
[soldier path](../../tools/shapes/tactical_routes.py) and two reach bands. It can start at a
landing, require a stop, suggest cover facing the destination and solve the reverse trip.
Use [mapmaker tactical route and range](../../tools/mapmaking/tactical_commands.py) with
--help for the same options. Checked synthetic directed and blocked paths, the browser strip and
two quick builds. Stored and predicted costs agreed at 6 + 8 and 5.41 + 9.41 in reverse through
the other stop. These costs do not establish turn limits.
