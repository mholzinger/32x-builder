#!/bin/sh
set -eu
trap 'printf "load_core /media/fat/backrooms-balanced.mgl\n" > /dev/MiSTer_cmd' EXIT
printf "load_core /media/fat/opt-wall-walking-partitions-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-partitions-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-partitions-0-t0
printf "load_core /media/fat/opt-wall-walking-partitions-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-partitions-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-partitions-1-t1
printf "load_core /media/fat/opt-wall-walking-partitions-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-partitions-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-partitions-1-t2
printf "load_core /media/fat/opt-wall-walking-partitions-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-partitions-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-partitions-0-t3
printf "load_core /media/fat/opt-wall-walking-corridor-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-corridor-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-corridor-0-t0
printf "load_core /media/fat/opt-wall-walking-corridor-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-corridor-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-corridor-1-t1
printf "load_core /media/fat/opt-wall-walking-corridor-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-corridor-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-corridor-1-t2
printf "load_core /media/fat/opt-wall-walking-corridor-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-corridor-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-corridor-0-t3
printf "load_core /media/fat/opt-wall-crouch-crawl-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-crouch-crawl-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-crouch-crawl-0-t0
printf "load_core /media/fat/opt-wall-crouch-crawl-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-crouch-crawl-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-crouch-crawl-1-t1
printf "load_core /media/fat/opt-wall-crouch-crawl-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-crouch-crawl-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-crouch-crawl-1-t2
printf "load_core /media/fat/opt-wall-crouch-crawl-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-crouch-crawl-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-crouch-crawl-0-t3
printf "load_core /media/fat/opt-wall-walking-room-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-room-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-room-0-t0
printf "load_core /media/fat/opt-wall-walking-room-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-room-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-room-1-t1
printf "load_core /media/fat/opt-wall-walking-room-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-room-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-room-1-t2
printf "load_core /media/fat/opt-wall-walking-room-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-wall-walking-room-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-wall-walking-room-0-t3
