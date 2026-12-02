
#pragma once
#ifndef _BOUNDARY_LAYER_PARAMETERS_H_
#define _BOUNDARY_LAYER_PARAMETERS_H_
#include "../common/parameters.h"
#include "tetgrid_dt/tetrahedral_mesh_parameters.h"
#include <string>
namespace TiGER {
struct ALMBoundaryLayerParameters : public APIPara {
    DEFINE_SETTER(bool, vgrid_multiple_normal, ALMBoundaryLayerParameters, false);
    DEFINE_SETTER(int, vgrid_number_of_layer, ALMBoundaryLayerParameters, 10);
    DEFINE_SETTER(double, vgrid_step_length, ALMBoundaryLayerParameters, 1);
    DEFINE_SETTER(double, vgrid_ratio, ALMBoundaryLayerParameters, 1.2);
    DEFINE_SETTER(std::vector<int>, vgrid_number_of_layer_vec, ALMBoundaryLayerParameters, {});
    DEFINE_SETTER(std::vector<double>, vgrid_step_length_vec, ALMBoundaryLayerParameters, {});
    DEFINE_SETTER(std::vector<double>, vgrid_ratio_vec, ALMBoundaryLayerParameters, {});
    DEFINE_SETTER(int, vgrid_max_layer_diff, ALMBoundaryLayerParameters, 6);
    DEFINE_SETTER(double, vgrid_max_ratio_diff, ALMBoundaryLayerParameters, 0.25);
    DEFINE_SETTER(std::vector<double>, vgrid_max_skewness, ALMBoundaryLayerParameters, (std::vector<double>{0.9, 1}));
    DEFINE_SETTER(std::vector<double>, vgrid_max_orth, ALMBoundaryLayerParameters, (std::vector<double>{1, 1}));
    DEFINE_SETTER(double, vgrid_isotropic_height, ALMBoundaryLayerParameters, 1.0);
    DEFINE_SETTER(double, vgrid_clearance, ALMBoundaryLayerParameters, -1);
    DEFINE_SETTER(bool, vgrid_output_io, ALMBoundaryLayerParameters, false);
    DEFINE_SETTER(std::string, vgrid_output_dir, ALMBoundaryLayerParameters, "");
};
struct FullBoundaryLayerParameters : public APIPara {
    DEFINE_SETTER(int, FullLayer_number_of_layer, FullBoundaryLayerParameters, 10);
    DEFINE_SETTER(double, FullLayer_step_length, FullBoundaryLayerParameters, 1.0);
    DEFINE_SETTER(bool, FullLayer_fast_intersection, FullBoundaryLayerParameters, true);
    DEFINE_SETTER(bool, FullLayer_preMultiple, FullBoundaryLayerParameters, false);
    DEFINE_SETTER(std::vector<double>, FullLayer_step_length_vec, FullBoundaryLayerParameters, {});
    DEFINE_SETTER(bool, FullLayer_output_io, FullBoundaryLayerParameters, true);
};
struct HybridParameters
    : virtual public ALMBoundaryLayerParameters
    , virtual public FullBoundaryLayerParameters
    , virtual public TetrahedraParameters {};
} // namespace TiGER

#endif // _DISCRETIZE_CURVE_PARAMETERS_H_
