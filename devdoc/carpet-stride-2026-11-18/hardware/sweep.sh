#!/bin/sh
set -eu
trap 'printf "load_core /media/fat/backrooms-balanced.mgl\n" > /dev/MiSTer_cmd' EXIT
printf "load_core /media/fat/opt-carpet-room-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-room-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-room-0-t0
printf "load_core /media/fat/opt-carpet-room-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-room-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-room-1-t1
printf "load_core /media/fat/opt-carpet-room-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-room-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-room-1-t2
printf "load_core /media/fat/opt-carpet-room-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-room-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-room-0-t3
printf "load_core /media/fat/opt-carpet-corridor-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-corridor-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-corridor-0-t0
printf "load_core /media/fat/opt-carpet-corridor-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-corridor-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-corridor-1-t1
printf "load_core /media/fat/opt-carpet-corridor-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-corridor-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-corridor-1-t2
printf "load_core /media/fat/opt-carpet-corridor-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-corridor-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-corridor-0-t3
printf "load_core /media/fat/opt-carpet-crawl-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-crawl-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-crawl-0-t0
printf "load_core /media/fat/opt-carpet-crawl-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-crawl-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-crawl-1-t1
printf "load_core /media/fat/opt-carpet-crawl-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-crawl-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-crawl-1-t2
printf "load_core /media/fat/opt-carpet-crawl-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-crawl-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-crawl-0-t3
printf "load_core /media/fat/opt-carpet-partitions-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-partitions-0-t0\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-partitions-0-t0
printf "load_core /media/fat/opt-carpet-partitions-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-partitions-1-t1\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-partitions-1-t1
printf "load_core /media/fat/opt-carpet-partitions-1.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-partitions-1-t2\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-partitions-1-t2
printf "load_core /media/fat/opt-carpet-partitions-0.mgl\n" > /dev/MiSTer_cmd
sleep 28
printf "screenshot opt-carpet-partitions-0-t3\n" > /dev/MiSTer_cmd
sleep 2
echo captured-opt-carpet-partitions-0-t3
