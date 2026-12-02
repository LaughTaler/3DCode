#pragma once
#include <Eigen/Dense>
#include <common/definitions.h>
#include <liwgeom/geometry_data_struct.h>

namespace TiGER {
   enum EndCondition {
      SpecifiedD2 = 0, // free form end
      SpecifiedD1,     // clipping form end
      Parabolic,       // parabolic form end
   };

   struct GeometryCurve_Ferguson : public GeometryCurve {
    public:
      GeometryCurve_Ferguson() {};
      GeometryCurve_Ferguson(std::vector<vec3d> curvepnt);
      ~GeometryCurve_Ferguson() {};

      int initialize(vec3d data_points[], int npnts,    /* 型值点数组 */
                     EndCondition e_cond = SpecifiedD2, /* 指明端点条件 */
                     vec3d v0 = vec3d(0.0, 0.0, 0.0),   /* 首点参数 */
                     vec3d vn = vec3d(0.0, 0.0, 0.0) /* 末点参数 */);
      virtual void destroy();

    public:
      /*for the curve*/
      std::vector<vec3d> d0_vector; /* 型值点数组 */

      std::vector<int> ptsIdx;

      std::vector<vec3d> d1_vector; /* 型值点切向量数组 */

      std::vector<double> arc_length; /* 弧长数组, 前data_point_num-1个成员为各个分段曲线的弧长，
                             最后一个成员为总弧长 */
      int data_point_num;             /* 型值点数目 */

      EndCondition end_condition; /* 端点条件 */
      vec3d _v0, _vn;             /* 首末点的端点条件参数值 */

      /*for the curve segment*/
      std::vector<vec3d> cv_seg_d0_coeff; /* 所有曲线段的位置向量系数 size = data_point_num * 4 */
      std::vector<vec3d> cv_seg_d1_coeff; /* 所有曲线段的切向量系数 size = data_point_num * 3 */
      std::vector<vec3d> cv_seg_d2_coeff; /* 所有曲线段的二阶向量系数 size = data_point_num * 2 */

      std::vector<double> cv_seg_d1_module_coeff; /* 所有曲线段的切向量模函数的系数数组 size = data_point_num * 5 */

      double cur_seg_d1_module_coeff[5]; /* 当前曲线段的切向量模函数的系数数组 */
      vec3d base_point;                  /* 基曲线，用于静态函数，如calc_pnt_curve_sq_dist */
   };
} // namespace TiGER
