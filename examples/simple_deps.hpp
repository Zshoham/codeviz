#pragma once
#include <cmath>
#include <string>

// A rectangle where area and diagonal depend on width and height.
class Rectangle {
public:
  Rectangle(double w, double h)
      : width(w), height(h), area(width * height),
        diagonal(std::sqrt(width * width + height * height)) {}

private:
  double width;
  double height;
  double area;
  double diagonal;
};

// A user profile where display_name and email_domain depend on earlier members.
class UserProfile {
public:
  UserProfile(std::string first, std::string last, std::string email)
      : first_name(std::move(first)), last_name(std::move(last)),
        display_name(first_name + " " + last_name),
        email_address(std::move(email)),
        email_domain(email_address.substr(email_address.find('@') + 1)) {}

private:
  std::string first_name;
  std::string last_name;
  std::string display_name;
  std::string email_address;
  std::string email_domain;
};
