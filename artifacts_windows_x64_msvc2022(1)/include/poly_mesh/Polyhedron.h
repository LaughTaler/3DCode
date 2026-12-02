#ifndef _TIGER_POLYHEDRON_H_
#define _TIGER_POLYHEDRON_H_

#include <Eigen/Dense>
#include <vector>
#include <set>
#include <map>
#include <cmath>
#include <stdexcept>
#include <algorithm>
#include <array>
#include <iostream>
#include <queue>
#include <utility>

struct VoroFace {
    int id;                         // 全局 face id（1-based 写 CGNS）
    std::vector<int> points;        // 点序（右手法则，指向 owner cell 外）
    // std::map<int, Eigen::Vector3d> pointCoords;

    int owner;                      // 拥有该面的 cell id
    int neighbor;                   // 相邻 cell id（-1 表示 boundary）
    int surface_id;                 // boundary id（internal face = -1）

    Eigen::Vector3d normal;        // 法向量（指向 owner cell 外）
    bool cal_normal = false;

    double area;
    bool cal_area = false;

    Eigen::Vector3d centroid;
    bool cal_centroid = false;

    bool is_visited = false;

    // 默认构造函数
    VoroFace() : id(0), owner(-1), neighbor(-1), surface_id(-1), area(0.0) {}

    VoroFace(int face_id, std::vector<int> points, int owner, int surface_id) : 
        id(face_id), points(points), owner(owner), neighbor(-1), surface_id(surface_id) {}

    VoroFace(std::vector<int> points, int surface_id) : 
        points(points), surface_id(surface_id) {}

    void setneighbor(int neighbor_cell_id) {
        neighbor = neighbor_cell_id;
    }

    void setowner(int owner_cell_id) {
        owner = owner_cell_id;
    }

    int get_face_id() const {
        return id;
    }

    int get_surface_id() const {
        return surface_id;
    }

    std::vector<int> get_points() const {
        return points;
    }

    Eigen::Vector3d calculateNormal(const std::vector<std::array<double, 3>>& coords,
                                    bool force_recompute = false);

    double calculateArea(const std::vector<std::array<double, 3>>& coords,
                         bool force_recompute = false);

    Eigen::Vector3d calculateFaceCentroid_1(const std::vector<std::array<double, 3>>& coords,
                                            bool force_recompute = false);
};

enum VoroCellType {
    CORECELL,
    BOUNDARYCELL
};

struct VoroCell {
    std::set<int> points;
    // std::map<int, Eigen::Vector3d> pointCoords;

    std::vector<int> faces; // 存 face id，方向由正负号表示
    // std::vector<VoroFace*> cell_faces;

    Eigen::Vector3d cell_centroid;
    bool cal_centroid = false;

    double cell_volume;
    bool cal_volume = false;

    bool is_visited = false;

    VoroCellType celltype = CORECELL;

    void addPolygon(const std::vector<int>& polygon, int face_id) {
        for(int point : polygon) {
            points.insert(point);
        }

        faces.push_back(face_id);
    }
};

struct polyMesh {
    std::vector<std::array<double, 3>> coords;
    std::vector<int> vertex_class;

    std::vector<VoroCell> cells;   // 体单元
    std::vector<VoroFace> faces;   // 全局面（NGON）

    int nBoundaryFaces() const {
        int c = 0;
        for (auto& f : faces)
            if (f.neighbor < 0) ++c;
        return c;
    }

    void addNULLFace(){
        this->faces.resize(0);
        VoroFace f(0, std::vector<int>(), -1, -1);
        faces.push_back(f);
    }

    void CheckAndFixFaceWinding();
    void propagateWinding();
    void CheckVolume();

    void CellCheckAndFixFaceWinding(int cell_index);

    double calculateCellVolume(int cell_id);
    double calculateCellVolume(int cell_id, bool reverse_winding);

    bool CellSeed(int cell_index);
    void fixCellWindingFromFace(int cell_idx, int start_local_face_idx);

    Eigen::Vector3d calculatePolyhedronCentroid(int cell_index, bool force_recompute = false);
    Eigen::Vector3d calculatePolyhedronCentroid(int cell_index,
                                                const std::vector<std::array<double, 3>>& new_coords,
                                                bool force_recompute = false);

    double getMaxEdgeLength(int cell_index);

    void decomposeToTetrahedrons(int cell_index, 
        std::vector<std::tuple<Eigen::Vector3d, Eigen::Vector3d, Eigen::Vector3d, Eigen::Vector3d>>& tetrahedrons,
        double eps = 1e-12);

    Eigen::Vector3d calculateFaceCentroid(int face_index);

    Eigen::Vector3d calculateFaceNormal(int face_index);

    void clear_all_cal();

    void check_fate_face();
};



#endif
