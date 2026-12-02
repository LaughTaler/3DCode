#include <algorithm>
#include <array>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include <common/boundary_condition_map.hpp>

// The artifact's umbrella headers include Eigen even though PGrid_ALM does not
// use it. Eigen is not shipped in this artifact. These declarations mirror the
// public TiGER ABI types needed by PGrid_ALM and keep the bridge dependency-free.
namespace TiGER {
using arrayd3 = std::array<double, 3>;

struct SurfaceMesh {
    std::vector<arrayd3> coords;
    std::vector<std::array<double, 2>> uv;
    std::vector<std::array<int, 2>> edges;
    std::vector<std::array<int, 3>> tris;
    std::vector<std::array<int, 4>> quads;
    std::vector<int> regions;
    std::vector<std::set<int>> regions_set;
    std::vector<int> uv_regions;
    std::vector<arrayd3> point_normal;
    std::vector<arrayd3> facet_normal;
    std::vector<int> attribute_int;
    std::vector<double> point_attribute_double;
    std::vector<int> attribute_cell_int;
    std::vector<double> attribute_point_double;
    std::vector<double> attribute_cell_double;
    std::vector<arrayd3> attribute_point_normal;
    std::vector<arrayd3> attribute_cell_normal;
    std::vector<int> attribute_point_int;
    std::vector<int> attribute_cell_field_tags;
    std::vector<arrayd3> attribute_point_field_upper_vector;
    BoundaryConditionMap bc;
    std::vector<std::vector<int>> parent_face;
    std::vector<int> segment_id;
    std::vector<std::unordered_set<int>> v_conn_tris;
    std::vector<std::unordered_set<int>> v_conn_points;
    std::unordered_map<int, std::pair<int, int>> v_linemesh_index;
};

struct VolumeMesh : public SurfaceMesh {
    std::vector<std::array<int, 4>> tetras;
    std::vector<std::array<int, 6>> prisms;
    std::vector<std::array<int, 5>> pyramids;
    std::vector<std::array<int, 8>> hexs;
    std::vector<std::vector<int>> polygons;
    std::vector<int> tets_regions;
};

class APIPara {
public:
    APIPara& setParam1(int) { return *this; }
    APIPara& setParam2(double) { return *this; }
    APIPara build() { return APIPara{}; }
};

struct ALMBoundaryLayerParameters : public APIPara {
public:
    virtual ALMBoundaryLayerParameters& setvgrid_multiple_normal(bool value) {
        vgrid_multiple_normal = value; return *this;
    }
    virtual const bool& getvgrid_multiple_normal() const { return vgrid_multiple_normal; }
    virtual ALMBoundaryLayerParameters& setvgrid_number_of_layer(int value) {
        vgrid_number_of_layer = value; return *this;
    }
    virtual const int& getvgrid_number_of_layer() const { return vgrid_number_of_layer; }
    virtual ALMBoundaryLayerParameters& setvgrid_step_length(double value) {
        vgrid_step_length = value; return *this;
    }
    virtual const double& getvgrid_step_length() const { return vgrid_step_length; }
    virtual ALMBoundaryLayerParameters& setvgrid_ratio(double value) {
        vgrid_ratio = value; return *this;
    }
    virtual const double& getvgrid_ratio() const { return vgrid_ratio; }
    virtual ALMBoundaryLayerParameters& setvgrid_number_of_layer_vec(std::vector<int> value) {
        vgrid_number_of_layer_vec = std::move(value); return *this;
    }
    virtual const std::vector<int>& getvgrid_number_of_layer_vec() const { return vgrid_number_of_layer_vec; }
    virtual ALMBoundaryLayerParameters& setvgrid_step_length_vec(std::vector<double> value) {
        vgrid_step_length_vec = std::move(value); return *this;
    }
    virtual const std::vector<double>& getvgrid_step_length_vec() const { return vgrid_step_length_vec; }
    virtual ALMBoundaryLayerParameters& setvgrid_ratio_vec(std::vector<double> value) {
        vgrid_ratio_vec = std::move(value); return *this;
    }
    virtual const std::vector<double>& getvgrid_ratio_vec() const { return vgrid_ratio_vec; }
    virtual ALMBoundaryLayerParameters& setvgrid_max_layer_diff(int value) {
        vgrid_max_layer_diff = value; return *this;
    }
    virtual const int& getvgrid_max_layer_diff() const { return vgrid_max_layer_diff; }
    virtual ALMBoundaryLayerParameters& setvgrid_max_ratio_diff(double value) {
        vgrid_max_ratio_diff = value; return *this;
    }
    virtual const double& getvgrid_max_ratio_diff() const { return vgrid_max_ratio_diff; }
    virtual ALMBoundaryLayerParameters& setvgrid_max_skewness(std::vector<double> value) {
        vgrid_max_skewness = std::move(value); return *this;
    }
    virtual const std::vector<double>& getvgrid_max_skewness() const { return vgrid_max_skewness; }
    virtual ALMBoundaryLayerParameters& setvgrid_max_orth(std::vector<double> value) {
        vgrid_max_orth = std::move(value); return *this;
    }
    virtual const std::vector<double>& getvgrid_max_orth() const { return vgrid_max_orth; }
    virtual ALMBoundaryLayerParameters& setvgrid_isotropic_height(double value) {
        vgrid_isotropic_height = value; return *this;
    }
    virtual const double& getvgrid_isotropic_height() const { return vgrid_isotropic_height; }
    virtual ALMBoundaryLayerParameters& setvgrid_clearance(double value) {
        vgrid_clearance = value; return *this;
    }
    virtual const double& getvgrid_clearance() const { return vgrid_clearance; }
    virtual ALMBoundaryLayerParameters& setvgrid_output_io(bool value) {
        vgrid_output_io = value; return *this;
    }
    virtual const bool& getvgrid_output_io() const { return vgrid_output_io; }
    virtual ALMBoundaryLayerParameters& setvgrid_output_dir(std::string value) {
        vgrid_output_dir = std::move(value); return *this;
    }
    virtual const std::string& getvgrid_output_dir() const { return vgrid_output_dir; }

protected:
    bool vgrid_multiple_normal = false;
    int vgrid_number_of_layer = 10;
    double vgrid_step_length = 1.0;
    double vgrid_ratio = 1.2;
    std::vector<int> vgrid_number_of_layer_vec;
    std::vector<double> vgrid_step_length_vec;
    std::vector<double> vgrid_ratio_vec;
    int vgrid_max_layer_diff = 6;
    double vgrid_max_ratio_diff = 0.25;
    std::vector<double> vgrid_max_skewness{0.9, 1.0};
    std::vector<double> vgrid_max_orth{1.0, 1.0};
    double vgrid_isotropic_height = 1.0;
    double vgrid_clearance = -1.0;
    bool vgrid_output_io = false;
    std::string vgrid_output_dir;
};

struct GeometrySurface;

namespace ptgrid {
__declspec(dllimport) void PGrid_ALM(
    const SurfaceMesh& boundary_mesh,
    const std::vector<std::shared_ptr<GeometrySurface>>& surfaces,
    const ALMBoundaryLayerParameters& args,
    VolumeMesh& vol_mesh,
    SurfaceMesh& out_boundary_mesh,
    SurfaceMesh& tris_boundary_mesh,
    std::vector<int>& tris_boundary_point_l2g);
} // namespace ptgrid
} // namespace TiGER

#ifdef _WIN32
#define BRIDGE_API extern "C" __declspec(dllexport)
#else
#define BRIDGE_API extern "C"
#endif

struct AlmResult {
    double* points;
    int point_count;
    int* prisms;
    int prism_count;
    int* front_tris;
    int front_tri_count;
};

static void clear_result(AlmResult* result) {
    if (result == nullptr) return;
    result->points = nullptr;
    result->point_count = 0;
    result->prisms = nullptr;
    result->prism_count = 0;
    result->front_tris = nullptr;
    result->front_tri_count = 0;
}

static void set_error(char* error, int capacity, const char* message) {
    if (error == nullptr || capacity <= 0) return;
    const char* text = message == nullptr ? "Unknown ALM error" : message;
    std::strncpy(error, text, static_cast<std::size_t>(capacity - 1));
    error[capacity - 1] = '\0';
}

BRIDGE_API int tiger_pgrid_alm(
    const double* points,
    int point_count,
    const int* triangles,
    int triangle_count,
    int number_of_layers,
    double first_layer_thickness,
    double growth_ratio,
    int multiple_normal,
    const int* number_of_layer_vec,
    int number_of_layer_vec_count,
    const double* step_length_vec,
    int step_length_vec_count,
    const double* ratio_vec,
    int ratio_vec_count,
    int max_layer_diff,
    double max_ratio_diff,
    const double* max_skewness,
    int max_skewness_count,
    const double* max_orth,
    int max_orth_count,
    double isotropic_height,
    double clearance,
    int output_io,
    const char* output_dir,
    AlmResult* result,
    char* error,
    int error_capacity) {
    clear_result(result);
    if (error != nullptr && error_capacity > 0) error[0] = '\0';

    if (result == nullptr || points == nullptr || triangles == nullptr ||
        point_count <= 0 || triangle_count <= 0 || number_of_layers <= 0 ||
        first_layer_thickness <= 0.0 || growth_ratio <= 0.0) {
        set_error(error, error_capacity, "Invalid argument passed to tiger_pgrid_alm");
        return 1;
    }

    try {
        TiGER::SurfaceMesh boundary_mesh;
        boundary_mesh.coords.reserve(static_cast<std::size_t>(point_count));
        for (int i = 0; i < point_count; ++i) {
            boundary_mesh.coords.push_back({
                points[3 * i], points[3 * i + 1], points[3 * i + 2]});
        }
        boundary_mesh.tris.reserve(static_cast<std::size_t>(triangle_count));
        for (int i = 0; i < triangle_count; ++i) {
            boundary_mesh.tris.push_back({
                triangles[3 * i], triangles[3 * i + 1], triangles[3 * i + 2]});
        }
        boundary_mesh.regions.assign(static_cast<std::size_t>(triangle_count), 0);

        TiGER::ALMBoundaryLayerParameters args;
        args.setvgrid_number_of_layer(number_of_layers)
            .setvgrid_step_length(first_layer_thickness)
            .setvgrid_ratio(growth_ratio)
            .setvgrid_multiple_normal(multiple_normal != 0)
            .setvgrid_max_layer_diff(max_layer_diff)
            .setvgrid_max_ratio_diff(max_ratio_diff)
            .setvgrid_isotropic_height(isotropic_height)
            .setvgrid_clearance(clearance)
            .setvgrid_output_io(output_io != 0)
            .setvgrid_output_dir(output_dir == nullptr ? "" : output_dir);
        if (number_of_layer_vec != nullptr && number_of_layer_vec_count > 0) {
            args.setvgrid_number_of_layer_vec(std::vector<int>(
                number_of_layer_vec, number_of_layer_vec + number_of_layer_vec_count));
        }
        if (step_length_vec != nullptr && step_length_vec_count > 0) {
            args.setvgrid_step_length_vec(std::vector<double>(
                step_length_vec, step_length_vec + step_length_vec_count));
        }
        if (ratio_vec != nullptr && ratio_vec_count > 0) {
            args.setvgrid_ratio_vec(std::vector<double>(
                ratio_vec, ratio_vec + ratio_vec_count));
        }
        if (max_skewness != nullptr && max_skewness_count > 0) {
            args.setvgrid_max_skewness(std::vector<double>(
                max_skewness, max_skewness + max_skewness_count));
        }
        if (max_orth != nullptr && max_orth_count > 0) {
            args.setvgrid_max_orth(std::vector<double>(
                max_orth, max_orth + max_orth_count));
        }

        std::vector<std::shared_ptr<TiGER::GeometrySurface>> symmetry_surfaces;
        TiGER::VolumeMesh volume_mesh;
        TiGER::SurfaceMesh side_boundary_mesh;
        TiGER::SurfaceMesh top_boundary_mesh;
        std::vector<int> top_point_l2g;

        TiGER::ptgrid::PGrid_ALM(
            boundary_mesh,
            symmetry_surfaces,
            args,
            volume_mesh,
            side_boundary_mesh,
            top_boundary_mesh,
            top_point_l2g);

        result->point_count = static_cast<int>(volume_mesh.coords.size());
        result->prism_count = static_cast<int>(volume_mesh.prisms.size());
        result->front_tri_count = static_cast<int>(top_boundary_mesh.tris.size());

        if (result->point_count > 0) {
            result->points = static_cast<double*>(
                std::malloc(sizeof(double) * 3 * static_cast<std::size_t>(result->point_count)));
            if (result->points == nullptr) throw std::bad_alloc();
            for (int i = 0; i < result->point_count; ++i) {
                for (int j = 0; j < 3; ++j) {
                    result->points[3 * i + j] = volume_mesh.coords[static_cast<std::size_t>(i)][j];
                }
            }
        }

        if (result->prism_count > 0) {
            result->prisms = static_cast<int*>(
                std::malloc(sizeof(int) * 6 * static_cast<std::size_t>(result->prism_count)));
            if (result->prisms == nullptr) throw std::bad_alloc();
            for (int i = 0; i < result->prism_count; ++i) {
                for (int j = 0; j < 6; ++j) {
                    result->prisms[6 * i + j] = volume_mesh.prisms[static_cast<std::size_t>(i)][j];
                }
            }
        }

        if (result->front_tri_count > 0) {
            result->front_tris = static_cast<int*>(
                std::malloc(sizeof(int) * 3 * static_cast<std::size_t>(result->front_tri_count)));
            if (result->front_tris == nullptr) throw std::bad_alloc();
            for (int i = 0; i < result->front_tri_count; ++i) {
                const auto& tri = top_boundary_mesh.tris[static_cast<std::size_t>(i)];
                for (int j = 0; j < 3; ++j) {
                    const int local_id = tri[j];
                    result->front_tris[3 * i + j] =
                        local_id >= 0 && local_id < static_cast<int>(top_point_l2g.size())
                            ? top_point_l2g[static_cast<std::size_t>(local_id)]
                            : local_id;
                }
            }
        }
        return 0;
    } catch (const std::exception& exc) {
        std::free(result->points);
        std::free(result->prisms);
        std::free(result->front_tris);
        clear_result(result);
        set_error(error, error_capacity, exc.what());
        return 2;
    } catch (...) {
        std::free(result->points);
        std::free(result->prisms);
        std::free(result->front_tris);
        clear_result(result);
        set_error(error, error_capacity, "Unknown C++ exception from PGrid_ALM");
        return 3;
    }
}

BRIDGE_API void tiger_alm_free(AlmResult* result) {
    if (result == nullptr) return;
    std::free(result->points);
    std::free(result->prisms);
    std::free(result->front_tris);
    clear_result(result);
}
