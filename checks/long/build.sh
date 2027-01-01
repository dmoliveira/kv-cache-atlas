#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
mkdir -p dist
prefix=$(brew --prefix)
c++ -O3 -std=c++17 -dynamiclib -I"$prefix/include" -L"$prefix/lib" \
  -Wl,-rpath,"$prefix/lib" checks/long/llama_bridge.cpp \
  -lllama -lggml -lggml-base -o dist/atlas_llama.dylib
