/**
 * @file tmeshsurf_opt.h
 * @author TaoranLiu
 * @brief Surface Mesh Remeshing Parameter Configuration.
 * @version 0.2
 * @date 2025-09-21
 *
 * @copyright Copyright (c) 2025
 *
 */

#ifndef _TMESHSURF_OPT_H_
#define _TMESHSURF_OPT_H_

#include "common/parameters.h"
#include <array>
#include <functional>
#include <string>
#include <utility>
#include <vector>

namespace TiGER {

/**
 * @brief Wrapper class for Surface Remeshing Parameters.
 *
 * This class inherits from APIPara to support the framework's standard parameter
 * setting/getting mechanisms. It controls the behavior of the surface remeshing
 * algorithms, including size field generation, feature preservation, and
 * optimization iterations.
 */
class TMeshSurfRemeshParameter : public APIPara {
public:
    /**
     * @brief Callback for point projection.
     * Projects a point (x,y,z) onto the underlying geometry surface.
     * Args: (in_x, in_y, in_z, out_x, out_y, out_z)
     */
    using ProjectionFunc = std::function<
        void(const double &, const double &, const double &, double &, double &, double &)>;

    /**
     * @brief Callback for custom size field.
     * Queries the target edge length at a specific spatial location.
     * Args: (x, y, z) -> target_length
     */
    using SizeFieldFunc = std::function<double(const double &, const double &, const double &)>;

public:
    /// @name Debug & Logging
    /// @{

    /**
     * @brief Enable debug mode.
     * If true, intermediate files (e.g., size fields, iterations) and parameter logs
     * will be written to disk with timestamps.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_debug, TMeshSurfRemeshParameter, false)

    /**
     * @brief Log verbosity level.
     * 0 = Silent
     * 1 = Info (Standard progress)
     * 2 = Debug (Detailed algorithm steps)
     * @default 1
     */
    DEFINE_SETTER(int, tremesh_log_level, TMeshSurfRemeshParameter, 1)
    /// @}

    /// @name Size Field Parameters (Mesh Density Control)
    /// @{

    /**
     * @brief Interpret size parameters as absolute values.
     * - false: Sizes (hmax, hmin, etc.) are relative to the bounding box diagonal length.
     * - true: Sizes are absolute units (e.g., meters, millimeters).
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_absolute_size, TMeshSurfRemeshParameter, false)

    /**
     * @brief Adaptive size field conformality factor.
     * Controls how closely the mesh size adapts to curvature. Smaller values result
     * in denser meshes in high-curvature regions.
     * Value is relative to bbox diagonal if absolute_size is false.
     * @default 1e-3
     */
    DEFINE_SETTER(double, tremesh_eps, TMeshSurfRemeshParameter, 1e-3)

    /**
     * @brief Maximum allowed edge length.
     * Upper bound for the size field.
     * @default 0.1 (10% of bbox diagonal)
     */
    DEFINE_SETTER(double, tremesh_hmax, TMeshSurfRemeshParameter, 0.1)

    /**
     * @brief Minimum allowed edge length.
     * Lower bound for the size field to prevent over-refinement.
     * @default 0.001 (0.1% of bbox diagonal)
     */
    DEFINE_SETTER(double, tremesh_hmin, TMeshSurfRemeshParameter, 0.001)

    /**
     * @brief Size field gradient (grading) control.
     * Controls the rate of change in element size between adjacent regions.
     * - 1.0: No change allowed (uniform).
     * - >1.0: Allows gradual transition. Typical values: 1.1 - 1.3.
     * @default 1.2
     */
    DEFINE_SETTER(double, tremesh_hbeta, TMeshSurfRemeshParameter, 1.2)

    /**
     * @brief Number of smoothing iterations for the size field.
     * Smooths the target edge length distribution to create higher quality transitions.
     * @default 0
     */
    DEFINE_SETTER(int, tremesh_smooth_sf, TMeshSurfRemeshParameter, 0)

    /**
     * @brief Whether to apply size for every interaction.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_all_size, TMeshSurfRemeshParameter, false)

    /**
     * @brief Whether to apply boundary curvature to size field.
     * If true, boundary curvature information is incorporated into the size field.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_boundary_curvature, TMeshSurfRemeshParameter, false)
    
    /**
     * @brief 自适应确定合并操作的次数
     */
    DEFINE_SETTER(bool, tremesh_b_ada_collapse, TMeshSurfRemeshParameter, false)



    /// @}

    /// @name Feature Preservation & Geometric Constraints
    /// @{

    /**
     * @brief Envelope distance constraint.
     * Maximum allowed deviation from the original surface.
     * - -1: Disabled.
     * - >0: Enabled (value is relative or absolute based on absolute_size setting).
     * @default -1
     */
    DEFINE_SETTER(double, tremesh_envelope_dis, TMeshSurfRemeshParameter, -1)

    /**
     * @brief Feature edge detection angle threshold (in degrees).
     * Edges with dihedral angles larger than this will be preserved as feature lines.
     * - -1: Auto-detection disabled.
     * - Range: (0, 180).
     * @default -1
     */
    DEFINE_SETTER(double, tremesh_feature_angle_, TMeshSurfRemeshParameter, -1)
    /// @}

    /// @name Remeshing Operations (Algorithm Iterations)
    /// @{

    /**
     * @brief Target minimum triangle angle (in degrees).
     * Used to guide quality improvement operations.
     * @default 10
     */
    DEFINE_SETTER(double, tremesh_target_min_angle, TMeshSurfRemeshParameter, 10);

    /**
     * @brief Maximum number of global remeshing passes.
     * Each pass consists of Split -> Collapse -> Swap -> Smooth operations.
     * @default 5
     */
    DEFINE_SETTER(int, tremesh_max_pass, TMeshSurfRemeshParameter, 5)

    /**
     * @brief Number of Edge Split iterations per pass.
     * Splits edges longer than the target length.
     * @default 1
     */
    DEFINE_SETTER(int, tremesh_split_num, TMeshSurfRemeshParameter, 1)

    /**
     * @brief Number of Edge Collapse iterations per pass.
     * Collapses edges shorter than the target length.
     * @default 1
     */
    DEFINE_SETTER(int, tremesh_collapse_num, TMeshSurfRemeshParameter, 1)

    /**
     * @brief Enable quality check during edge collapse.
     * If true, only collapses that do not degrade mesh quality are performed.
     * @default true
     */
    DEFINE_SETTER(bool, tremesh_b_collapse_quality_check, TMeshSurfRemeshParameter, false);

    /**
     * @brief Number of Edge Swap iterations per pass.
     * Optimizes vertex valence and element quality.
     * @default 1
     */
    DEFINE_SETTER(int, tremesh_swap_num, TMeshSurfRemeshParameter, 1)

    /**
     * @brief Number of Vertex Smoothing iterations per pass.
     * Relocates vertices (tangential smoothing) to improve triangle shapes.
     * @default 1
     */
    DEFINE_SETTER(int, tremesh_smooth_num, TMeshSurfRemeshParameter, 1)

    /**
     * @brief Whether to run remeshing operations in parallel.
     * If true, enables parallel processing for supported operations.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_parallel, TMeshSurfRemeshParameter, false)

    /**
     * @brief Number of post-processing quality improvement iterations.
     * Runs additional optimization after the main loop to fix worst-quality elements.
     * @default 0
     */
    DEFINE_SETTER(int, tremesh_quality_post_num, TMeshSurfRemeshParameter, 0)
    /// @}

    /// @name Advanced Constraints & Flags
    /// @{

     /**
     * @brief Whether to use AABB tree for spatial queries.
     * Enables axis-aligned bounding box tree acceleration.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_use_AABB_tree, TMeshSurfRemeshParameter, false)

    /**
     * @brief Whether to skip intersection checking.
     * Warning: Enabling this is risky but faster.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_no_inter_check, TMeshSurfRemeshParameter, false)

    /**
     * @brief Enable external projection function.
     * If true, `projection_fun` must be set.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_extern_projection, TMeshSurfRemeshParameter, false)

    /**
     * @brief Enable external size field function.
     * If true, `size_function` must be set.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_extern_sizefield, TMeshSurfRemeshParameter, false)

    /**
     * @brief Enable per-facet size constraints.
     * If true, uses `facet_size_pair`.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_facet_size, TMeshSurfRemeshParameter, false)

    /**
     * @brief Enable per-facet ID/Number constraints.
     * If true, uses `facet_num_pair`.
     * @default false
     */
    DEFINE_SETTER(bool, tremesh_b_facet_num, TMeshSurfRemeshParameter, false)

    /**
     * @brief Scaling factor for number constraints.
     * Used when specific element counts are requested.
     * Range: [0.1, 0.5]
     * @default 0.1
     */
    DEFINE_SETTER(double, tremesh_num_scale, TMeshSurfRemeshParameter, 0.1)

    /**
     * @brief Duplicate point removal threshold.
     * Distance threshold to merge vertices before processing.
     * - -1: Do not remove duplicate points.
     * @default -1
     */
    DEFINE_SETTER(double, tremesh_duplicate_point_eps, TMeshSurfRemeshParameter, -1)

    /**
     * @brief Maximum allowed edge ratio.
     * Ratio of longest edge to shortest edge in a triangle.
     * - -1: Not used.
     * @default -1
     */
    DEFINE_SETTER(double, tremesh_edge_ratio, TMeshSurfRemeshParameter, -1)

    /**
     * @brief Edge ratio angle constraint.
     * - -1: Not used.
     * @default -1
     */
    DEFINE_SETTER(double, tremesh_edge_ratio_angle, TMeshSurfRemeshParameter, -1)

    /**
     * @brief Number of passes to apply edge ratio angle constraint.
     * @default 3
     */
    DEFINE_SETTER(int, tremesh_edge_ratio_angle_pass, TMeshSurfRemeshParameter, 3)
    /// @}

public:
    // ========================================================================
    // Non-Macro Members (Complex Types)
    // ========================================================================

    /**
     * @brief Custom point projection callback.
     * Required if `tremesh_b_extern_projection` is true.
     */
    ProjectionFunc projection_fun = nullptr;

    /**
     * @brief Custom size field callback.
     * Required if `tremesh_b_extern_sizefield` is true.
     */
    SizeFieldFunc size_function = nullptr;

    /// @name Feature Edge Data
    /// @{

    /**
     * @brief Conformal edges with specific IDs.
     * Format: {vertex_idx_1, vertex_idx_2, edge_id}
     * These edges are topology-preserved and carry an ID.
     */
    std::vector<std::array<int, 3>> conformal_edge_have_id;

    /**
     * @brief Conformal edges (Topology Preserved).
     * List of paths (vector of vertex indices) that must exist in the output mesh.
     * The geometry of these edges is preserved.
     */
    std::vector<std::vector<int>> conformal_edge;

    /**
     * @brief Constrained edges (Position Constrained).
     * List of paths where vertices are constrained to lie on the curve,
     * but the topology might change (e.g., splitting).
     */
    std::vector<std::vector<int>> constrained_edge;
    /// @}

    /// @name Facet Constraints
    /// @{

    /**
     * @brief Map of Facet ID to Target Size.
     * Pair: <Facet_ID, Target_Edge_Length>
     * Allows specifying different mesh sizes for different surface patches.
     */
    std::vector<std::pair<int, double>> facet_size_pair;

    /**
     * @brief Map of Facet ID to Target Element Count (approximate).
     * Pair: <Facet_ID, Target_Number_Of_Elements>
     */
    std::vector<std::pair<int, int>> facet_num_pair;
    /// @}

    /**
     * @brief Load parameters from a log file.
     *
     * Reads a log file generated by `writeRemeshParametersToLog` (usually found in
     * debug output) and populates this object. This is useful for reproducing
     * bugs or re-running specific configurations.
     *
     * @param logPath Path to the .log file.
     * @return true if parsing was successful.
     * @return false if file could not be opened.
     */
    bool loadFromLog(const std::string &logPath);
};

} // namespace TiGER

#endif // _TMESHSURF_OPT_H_