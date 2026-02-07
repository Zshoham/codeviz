#pragma once
#include <algorithm>
#include <cstddef>
#include <numeric>
#include <vector>
#include <string>

// A chain of dependencies: count -> total -> average -> scaled.
struct Statistics {
  Statistics(std::vector<int> data, double factor)
      : values(std::move(data)), count(values.size()),
        total(std::accumulate(values.begin(), values.end(), 0)),
        average(count > 0 ? static_cast<double>(total) / count : 0.0),
        scaled(average * factor),
        max_val(*std::max_element(values.begin(), values.end())),
        normalized(max_val != 0 ? average / max_val : 0.0) {}

  std::vector<int> values;
  std::size_t count;
  int total;
  double average;
  double scaled;
  int max_val;
  double normalized;
};

// A struct with no inter-member dependencies (all from constructor args).
struct Point3D {
  Point3D(double a, double b, double c) : x(a), y(b), z(c) {}

  double x;
  double y;
  double z;
};

// Multiple constructors with different dependency patterns.
class Connection {
public:
  Connection(std::string addr, int p)
      : host(std::move(addr)), port(p),
        endpoint(host + ":" + std::to_string(port)), is_secure(port == 443) {}

  Connection(std::string full_endpoint)
      : host(full_endpoint.substr(0, full_endpoint.find(':'))),
        port(std::stoi(full_endpoint.substr(full_endpoint.find(':') + 1))),
        endpoint(std::move(full_endpoint)), is_secure(port == 443) {}

private:
  std::string host;
  int port;
  std::string endpoint;
  bool is_secure;
};
