# Assignment 2: TCP server

CXX      = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -pedantic -pthread

.PHONY: all clean

all: server

server: server.cpp
	$(CXX) $(CXXFLAGS) -o server server.cpp

# Removes only the generated program.
clean:
	rm -f server
