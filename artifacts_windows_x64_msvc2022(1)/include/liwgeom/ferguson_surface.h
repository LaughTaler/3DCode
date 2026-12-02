#pragma once
#include <Eigen/Dense>
#include <common/definitions.h>
#include <geometry_data_struct.h>
#include <unordered_map>

namespace TiGER {
   class Tiger_API GeometrySurface_Ferguson : public GeometrySurface {
    public:
      GeometrySurface_Ferguson() {};
      GeometrySurface_Ferguson(std::vector<vec3d> data_points, int nu, int nv);
      ~GeometrySurface_Ferguson() {};

      int initialize(std::vector<vec3d> &data_points, int nu, int nv);

      void project_robust(const vec3d &_coord, vec2d &_uv, double &_sq_dist);

      void get_sample();

      std::vector<vec2d> sample2d;
      std::vector<vec3d> sample3d;

      int num_u, num_v;

      std::vector<vec3d> d0_vector;
      std::vector<vec3d> d1_u_vector;
      std::vector<vec3d> d1_v_vector;
      std::vector<vec3d> d2_uv_vector;

      std::vector<vec3d> patch_coeffs;

      std::vector<int> ptsIdx;
   };
} // namespace TiGER
