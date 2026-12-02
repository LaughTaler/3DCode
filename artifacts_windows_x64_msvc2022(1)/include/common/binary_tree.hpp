#pragma once
#include <Eigen/Core>
#include <Eigen/Geometry>
#include <array>
#include <iostream>
#include <limits>
#include <set>
#include <utility>
#include <vector>
#ifdef max
#undef max
#undef min
#endif
#define DIM DerivedV::ColsAtCompileTime
#ifdef max
#undef max
#undef min
#endif
namespace TiGER {
/**
 * @brief The axis aligned spatial tree for all
 * DerivedV::ColsAtCompileTimeensional simplex.
 *
 * For instance:
 * simplex: triangle , tree: octree
 * simplex: edge,      tree: quadtree
 *
 *
 * @tparam DerivedV simplex, decribed by a m*n matrix, while m=the number of
 * points, and n = DerivedV::ColsAtCompileTime
 */
template <typename DerivedV>
class BinaryTree {
public:
    // using DerivedV::ColsAtCompileTime =
    // DerivedV::ColsAtCompileTime;
    using BoxVector = Eigen::Matrix<double, 1, DerivedV::ColsAtCompileTime>;
    using Vertices = Eigen::Matrix<double, -1, DerivedV::ColsAtCompileTime>;
    using Topos = Eigen::Matrix<int, -1, DerivedV::RowsAtCompileTime>;
    using BoundingBox = std::array<double, 2 * DerivedV::ColsAtCompileTime>;
    using HashArray = std::array<size_t, 1 << DerivedV::ColsAtCompileTime>;
    using arrayd3 = std::array<double, 3>;
    BinaryTree() {}

    // Overload the assignment operator
    BinaryTree &operator=(const BinaryTree &other)
    {
        // Guard self assignment
        if (this == &other) {
            return *this;
        }

        // Copy the simple fields
        hash_array = other.hash_array;
        tree_node_array_ = other.tree_node_array_;
        tree_data_array_ = other.tree_data_array_;
        diag_len_of_box_ = other.diag_len_of_box_;

        // Return the existing object so we can chain this operator
        return *this;
    }

    explicit BinaryTree(const std::array<double, DerivedV::ColsAtCompileTime * 2> &initial_box)
    {
        tree_node_array_.emplace_back(0, std::numeric_limits<size_t>::max(), initial_box);
        generateChildHash();
        diag_len_of_box_ = 0;
        for (int i = 0; i < DIM; i++) {
            diag_len_of_box_ +=
                (initial_box[i] - initial_box[DIM + i]) * (initial_box[i] - initial_box[DIM + i]);
        }
        diag_len_of_box_ = std::sqrt(diag_len_of_box_);
    }

    explicit BinaryTree(const Vertices &V, const Topos &F)
    {
        std::array<double, 2 * DerivedV::ColsAtCompileTime> box_array;
        for (size_t i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            box_array[i] = V(0, i);
            box_array[i + DerivedV::ColsAtCompileTime] = V(0, i);
        }
        for (size_t i = 1; i < V.rows(); i++) {
            for (size_t k = 0; k < DerivedV::ColsAtCompileTime; k++) {
                box_array[k] = std::min(box_array[k], V(i, k));
                box_array[k + DerivedV::ColsAtCompileTime] =
                    std::max(box_array[k + DerivedV::ColsAtCompileTime], V(i, k));
            }
        }

        init(box_array);
        size_t index = std::numeric_limits<size_t>::max();
        for (int i = 0; i < F.rows(); i++) {
            DerivedV M;
            for (size_t k = 0; k < DerivedV::ColsAtCompileTime; k++) {
                M.row(k) = V.row(F(i, k));
            }

            index = insert(M, i, index);
        }
    }

    explicit BinaryTree(const DerivedV &box)
    {
        std::array<double, DerivedV::ColsAtCompileTime * 2> initial_box;
        for (int i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            initial_box[i] = box(0, i);
            initial_box[i + DerivedV::ColsAtCompileTime] = box(1, i);
        }
        tree_node_array_.emplace_back(0, std::numeric_limits<size_t>::max(), initial_box);
        generateChildHash();
        for (int i = 0; i < DIM; i++) {
            diag_len_of_box_ += (box[i] - box[DIM + i]) * (box[i] - box[DIM + i]);
        }
        diag_len_of_box_ = std::sqrt(diag_len_of_box_);
    }

    explicit BinaryTree(BoxVector &v1, BoxVector &v2)
    {
        std::array<double, DerivedV::ColsAtCompileTime * 2> initial_box;
        for (int i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            initial_box[i] = v1(i);
            initial_box[i + DerivedV::ColsAtCompileTime] = v2(i);
        }
        tree_node_array_.emplace_back(0, std::numeric_limits<size_t>::max(), initial_box);
        generateChildHash();
        for (int i = 0; i < DIM; i++) {
            diag_len_of_box_ +=
                (initial_box[i] - initial_box[DIM + i]) * (initial_box[i] - initial_box[DIM + i]);
        }
        diag_len_of_box_ = std::sqrt(diag_len_of_box_);
    }
    struct Data {
        Data()
            : simplex(DerivedV(DerivedV()))
            , local_hint(0)
        {}

        explicit Data(const DerivedV &s)
            : simplex(s)
            , local_hint(0)
        { ///> modify std::double::max() -> 0 due to the most
          /// greatest common ancester is zero.
            for (int i = 0; i < DIM; i++) {
                box[i] = s(0, i);
                box[i + DIM] = s(0, i);
            }
            for (int j = 1; j < s.rows(); j++) {
                for (int i = 0; i < DIM; i++) {
                    box[i] = std::min(box[i], s(j, i));
                    box[i + DIM] = std::max(box[i + DIM], s(j, i));
                }
            }
        }
        DerivedV simplex;
        BoundingBox box;
        size_t local_hint;
        size_t id;
    };
    struct TreeNode {
        TreeNode() = default;
        TreeNode(const size_t &current_id, const size_t &father_id, const BoundingBox &bbox)
            : id(current_id)
            , fatherid(father_id)
            , depth(0)
        {
            setbox(bbox);
        }
        size_t id;                    ///< the index of current node
        std::size_t fatherid;         ///< the index of father node of current node
        std::vector<size_t> children; ///> the index array of the children node within the tree
        std::vector<size_t> datas;    ///> the arrravector_to_matrixy that store the indexes of data
        BoundingBox box;
        BoundingBox coordcentor;
        size_t depth;
        inline void setbox(const BoundingBox &bbox)
        {
            box = bbox;
            for (int i = 0; i < DIM; i++) {
                coordcentor[i] = (box[i] + box[DIM + i]) * 0.5;
            }
        }
        inline bool isLeafNode() const { return children.empty(); }
    };

    void init(const Vertices &V, const Topos &F)
    {
        std::array<double, 2 * DerivedV::ColsAtCompileTime> box_array;
        for (size_t i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            box_array[i] = V(0, i);
            box_array[i + DerivedV::ColsAtCompileTime] = V(0, i);
        }
        for (size_t i = 1; i < V.rows(); i++) {
            for (size_t k = 0; k < DerivedV::ColsAtCompileTime; k++) {
                box_array[k] = std::min(box_array[k], V(i, k));
                box_array[k + DerivedV::ColsAtCompileTime] =
                    std::max(box_array[k + DerivedV::ColsAtCompileTime], V(i, k));
            }
        }

        init(box_array);
        size_t index = std::numeric_limits<size_t>::max();
        for (int i = 0; i < F.rows(); i++) {
            DerivedV M;
            for (size_t k = 0; k < DerivedV::RowsAtCompileTime; k++) {
                M.row(k) = V.row(F(i, k));
            }

            index = insert(M, i, index);
        }
    }

    //
    void init(const Vertices &V)
    {
        std::array<double, 2 * DerivedV::ColsAtCompileTime> box_array;
        for (size_t i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            box_array[i] = V(0, i);
            box_array[i + DerivedV::ColsAtCompileTime] = V(0, i);
        }
        for (size_t i = 1; i < V.rows(); i++) {
            for (size_t k = 0; k < DerivedV::ColsAtCompileTime; k++) {
                box_array[k] = std::min(box_array[k], V(i, k));
                box_array[k + DerivedV::ColsAtCompileTime] =
                    std::max(box_array[k + DerivedV::ColsAtCompileTime], V(i, k));
            }
        }

        init(box_array);
        size_t index = std::numeric_limits<size_t>::max();
        for (int i = 0; i < V.rows(); i++) {
            DerivedV M;
            M.row(0) = V.row(i);
            index = insert(M, i, index);
        }
    }
    //

    void get_hint(std::vector<int> &hints)
    {
        hints.reserve(tree_data_array_.size());
        for (int i = 0; i < tree_data_array_.size(); ++i) {
            hints.push_back(tree_data_array_[i].local_hint);
        }
    }

    /**
     * @brief 测试射线是否和包围盒有交
     *
     * @param[in] ori 射线源点
     * @param[in] dir 射线方向
     * @param[in] box 待判断的包围盒
     * @return true/false 是否相交
     * @author XuJianqi (solaxjq@163.com)
     * @date 2025-06-16
     */
    bool ray_bounding_box_intersect(const BoxVector &ori,
                                    const BoxVector &dir,
                                    const BoundingBox &box,
                                    double &distance) const
    {
#ifndef EPSILON
        const double EPSILON = 1e-8;
#endif
        double tmin = 0.0;
        double tmax = std::numeric_limits<double>::infinity();
        for (size_t i = 0; i < DIM; i++) {
            if (std::abs(dir[i]) < EPSILON) {
                if (ori[i] < box[i] || ori[i] > box[i + DIM]) {
                    return false;
                }
            } else {
                double invdir = 1.0 / dir[i];
                double t0 = (box[i] - ori[i]) * invdir;
                double t1 = (box[i + DIM] - ori[i]) * invdir;
                double tNear = std::min(t0, t1);
                double tFar = std::max(t0, t1);
                tmin = std::max(tmin, tNear);
                tmax = std::min(tmax, tFar);
            }
        }
        distance = tmin;
        return (tmax - tmin) > EPSILON;
    }

    void init(const BoundingBox &box)
    {
        if (tree_node_array_.size()) {
            throw std::runtime_error("The binary tree have be initialized.");
            return;
        }
        tree_node_array_.emplace_back(0, std::numeric_limits<size_t>::max(), box);
        generateChildHash();
        diag_len_of_box_ = 0;
        for (int i = 0; i < DIM; i++) {
            diag_len_of_box_ += (box[i] - box[DIM + i]) * (box[i] - box[DIM + i]);
        }
        diag_len_of_box_ = std::sqrt(diag_len_of_box_);
    }

    /**
     * @brief
     *
     * @param M means the simplex n * dim, n is the number of point.
     *
     * @return the index of the inserted element
     * @note Assuming that M must intersect with the box of node[id]
     */
    size_t insert(const DerivedV &M,
                  const size_t &simplex_id,
                  const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        Data data(M);
        data.id = simplex_id;
        size_t index = tree_data_array_.size();
        tree_data_array_.push_back(data);
        if (tree_data_array_.size() <= hint_id) {
            insert(simplex_id, 0);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (id != 0 && !beFullyIn(tree_node_array_[id].box, data.box)) {
                id = tree_node_array_[id].fatherid;
            }
            insert(simplex_id, id);
        }
        return index;
    }

    /**
     * @brief
     *
     * @param M means the
     *
     * @return the index of the inserted element
     * @note Assuming that M must intersect with the box of node[id]
     */
    size_t reinsert(const DerivedV &M,
                    const size_t &simplex_id,
                    const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        Data data(M);
        data.id = simplex_id;
        size_t index = simplex_id;
        tree_data_array_[simplex_id] = (data);
        if (tree_data_array_.size() <= hint_id) {
            insert(simplex_id, 0);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (id != 0 && !beFullyIn(tree_node_array_[id].box, data.box)) {
                id = tree_node_array_[id].fatherid;
            }
            insert(simplex_id, id);
        }
        return simplex_id;
    }

    void remove(const size_t &simplex_id,
                const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        if (tree_data_array_.size() <= hint_id) {
            removeRecursion(simplex_id, 0);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (!beFullyIn(tree_node_array_[id].box, tree_data_array_[simplex_id].box)) {
                id = tree_node_array_[id].fatherid;
            }
            removeRecursion(simplex_id, id);
        }
        //  tree_data_array_.erase(simplex_id); //todo set deleted
    }

    void query(const BoundingBox &box,
               std::vector<std::pair<DerivedV, BoundingBox>> &result,
               const size_t &hint_id = (std::numeric_limits<size_t>::max)()) const
    {
        std::vector<size_t> simplex_id_result;
        query(box, simplex_id_result, hint_id);
        if (DerivedV::RowsAtCompileTime > 1) {
            std::sort(simplex_id_result.begin(), simplex_id_result.end());
            auto index_it = std::unique(simplex_id_result.begin(), simplex_id_result.end());
            simplex_id_result.erase(index_it, simplex_id_result.end());
        }
        result.reserve(simplex_id_result.size());
        for (auto &id : simplex_id_result) {
            result.push_back(
                std::make_pair(tree_data_array_[id].simplex, tree_data_array_[id].box));
        }
    }

    void query(const BoxVector &query_xyz,
               const double &radius,
               std::vector<size_t> &result,
               const size_t &hint_id = (std::numeric_limits<size_t>::max)()) const
    {
        BoundingBox box;
        for (int i = 0; i < DerivedV::ColsAtCompileTime; ++i) {
            box[i] = query_xyz[i] - radius;
            box[i + DerivedV::ColsAtCompileTime] = query_xyz[i] + radius;
        }
        result.clear();
        query(box, result, hint_id);
        if (DerivedV::RowsAtCompileTime > 1) {
            std::sort(result.begin(), result.end());
            auto index_it = std::unique(result.begin(), result.end());
            result.erase(index_it, result.end());
        }
    }

    void query(const BoundingBox &box,
               std::vector<size_t> &result,
               const size_t &hint_id = (std::numeric_limits<size_t>::max)()) const
    {
        if (tree_data_array_.empty()) {
            return;
        }
        if (tree_data_array_.size() <= hint_id) {
            queryRecursion(box, 0, result);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (id != 0 && !beFullyIn(tree_node_array_[id].box, box)) {
                id = tree_node_array_[id].fatherid;
            }
            queryRecursion(box, id, result);
        }
        if (DerivedV::RowsAtCompileTime > 1) {
            /*if (result.size() > 10000) {
              std::cout << result.size() << std::endl;
              std::sort(result.begin(), result.end());
              auto index_it = std::unique(result.begin(), result.end());
              result.erase(index_it, result.end());
              while (1) {
                result.clear();
                if (tree_data_array_.size() <= hint_id) {
                  queryRecursion(box, 0, result);
                } else {
                  size_t id = tree_data_array_[hint_id].local_hint;
                  while (id != 0 && !beFullyIn(tree_node_array_[id].box, box)) {
                    id = tree_node_array_[id].fatherid;
                  }
                  queryRecursion(box, id, result);
                }
              }
            }*/
            std::sort(result.begin(), result.end());
            auto index_it = std::unique(result.begin(), result.end());
            result.erase(index_it, result.end());
        }
    }

    /**
     * @brief 查询射线与包围盒求交，记录所有可能存在交点的三角形下标
     *
     * @param[in] ori
     * @param[in] dir
     * @param[in] hint_id
     * @param[out] result
     */
    void query(const BoxVector &ori,
               const BoxVector &dir,
               std::vector<size_t> &result,
               const size_t &hint_id = (std::numeric_limits<size_t>::max)()) const
    {
        if (tree_data_array_.empty()) {
            return;
        }
        if (tree_data_array_.size() <= hint_id) {
            queryRecursion(ori, dir, 0, result);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (id != 0 && !ray_bounding_box_intersect(ori, dir, tree_data_array_[id].box)) {
                id = tree_node_array_[id].fatherid;
            }
            queryRecursion(ori, dir, id, result);
        }
        if (DerivedV::RowsAtCompileTime > 1) {
            std::sort(result.begin(), result.end());
            auto index_it = std::unique(result.begin(), result.end());
            result.erase(index_it, result.end());
        }
    }
    /**
     * @brief 查询射线与包围盒求交，记录距离最近的三角形
     *
     * @param[in] ori
     * @param[in] dir
     * @param[out] distance
     * @param[out] hit_id 命中的id
     * @param[in] hint_id
     * @return true/false
     */
    bool query(const BoxVector &ori,
               const BoxVector &dir,
               double &distance,
               size_t &hit_id,
               const size_t &hint_id = (std::numeric_limits<size_t>::max)()) const
    {
        distance = std::numeric_limits<double>::infinity();
        hit_id = -1;
        if (tree_data_array_.empty()) {
            return 0;
        }
        if (tree_data_array_.size() <= hint_id) {
            queryRecursion(ori, dir, 0, distance, hit_id);
        } else {
            size_t id = tree_data_array_[hint_id].local_hint;
            while (id != 0 &&
                   !ray_bounding_box_intersect(ori, dir, tree_node_array_[id].box, distance)) {
                id = tree_node_array_[id].fatherid;
            }
            queryRecursion(ori, dir, id, distance, hit_id);
        }
        return distance < std::numeric_limits<double>::infinity();
    }

    /**
     * @brief 判断射线是否与三角形相交
     *
     * @param[in] ori
     * @param[in] dir
     * @param[out] triIdx
     * @param[out] u,v,t 重心坐标
     * @param[in] tolerance 容差
     * @return true/false
     */
    bool rayTriangleIntersect(const Eigen::Vector3d &ori,
                              const Eigen::Vector3d &dir,
                              size_t triIdx,
                              double &t,
                              double &u,
                              double &v,
                              const double tolerance = 1e-8) const
    {
        // 从树中获取三角形数据
        auto triangle = tree_data_array_[triIdx].simplex;
        const auto &v0 = triangle.row(0);
        const auto &v1 = triangle.row(1);
        const auto &v2 = triangle.row(2);
        // 计算边向量
        arrayd3 edge1 = {v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]};
        arrayd3 edge2 = {v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]};
        // 计算行列式
        arrayd3 pvec = {dir[1] * edge2[2] - dir[2] * edge2[1],
                        dir[2] * edge2[0] - dir[0] * edge2[2],
                        dir[0] * edge2[1] - dir[1] * edge2[0]};

        double det = edge1[0] * pvec[0] + edge1[1] * pvec[1] + edge1[2] * pvec[2];
        // 如果行列式接近0，射线与三角形平行
        if (std::abs(det) < tolerance) {
            return false;
        }
        double invDet = 1.0 / det;
        // 计算u参数并测试边界
        arrayd3 tvec = {ori[0] - v0[0], ori[1] - v0[1], ori[2] - v0[2]};
        u = (tvec[0] * pvec[0] + tvec[1] * pvec[1] + tvec[2] * pvec[2]) * invDet;
        if (u < 0.0 || u > 1.0) {
            return false;
        }
        // 计算v参数并测试边界
        arrayd3 qvec = {tvec[1] * edge1[2] - tvec[2] * edge1[1],
                        tvec[2] * edge1[0] - tvec[0] * edge1[2],
                        tvec[0] * edge1[1] - tvec[1] * edge1[0]};
        v = (dir[0] * qvec[0] + dir[1] * qvec[1] + dir[2] * qvec[2]) * invDet;
        // 确保重心坐标有效
        if (v < 0.0 || u + v > 1.0) {
            return false;
        }
        // 计算t值
        t = (edge2[0] * qvec[0] + edge2[1] * qvec[1] + edge2[2] * qvec[2]) * invDet;
        // 确保交点在射线正方向上
        return t > tolerance;
    }

    size_t projection(const BoxVector &xyz,
                      BoxVector &ans_xyz,
                      const double reference_box_len = -1,
                      const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        size_t simplex_id;
        double distance;
        Eigen::Vector3d barycentric_coordinates; /// TODO : Not Vector3d maybe Vector2d.
        return queryNearestTriangle(xyz,
                                        simplex_id,
                                        distance,
                                        ans_xyz,
                                        barycentric_coordinates,
                                        reference_box_len,
                                        hint_id);
    }

    // return hint id
    size_t queryNearestTriangle(const BoxVector &xyz,
                                size_t &simplex_id,
                                double &distance,
                                BoxVector &closet_point,
                                Eigen::Vector3d &barycentric_coordinates,
                                const double reference_box_len = -1,
                                const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        if (tree_data_array_.empty() || tree_node_array_.empty()) {
            throw std::runtime_error("Tree is empty!");
            return 0;
        }

        distance = std::numeric_limits<double>::max();
        double query_length = reference_box_len;
        if (query_length <= 0) {
            query_length = diag_len_of_box_ * 1e-4;
        };

        assert(query_length > 0);

        std::vector<size_t> result;
        while (distance > 2 * query_length) {
            query_length *= 2;
            std::array<double, 6> box;
            for (int i = 0; i < 3; i++) {
                box[i] = xyz(0, i) - query_length;
                box[3 + i] = xyz(0, i) + query_length;
            }
            result.clear();
            this->query(box, result, hint_id);
            for (auto tsimplex_id : result) {
                double dis;
                BoxVector tcloset_point;
                Eigen::Vector3d tbarycentric_coordinates;
                Eigen::Matrix<double, 1, 3> P;
                P(0, 0) = xyz.x();
                P(0, 1) = xyz.y();
                P(0, 2) = xyz.z();

                this->point_simplex_distance(P,
                                             tree_data_array_[tsimplex_id].simplex,
                                             dis,
                                             tcloset_point,
                                             tbarycentric_coordinates);
                if (distance > dis) {
                    distance = dis;
                    barycentric_coordinates = tbarycentric_coordinates;
                    simplex_id = tsimplex_id;
                    closet_point = tcloset_point;
                }
                if (distance == 0) {
                    break;
                }
            }
            if (result.size() > 0 && distance > 0) {
                query_length = distance;
                std::array<double, 6> box;
                for (int i = 0; i < 3; i++) {
                    box[i] = xyz(0, i) - query_length;
                    box[3 + i] = xyz(0, i) + query_length;
                }
                result.clear();
                this->query(box, result, hint_id);
                for (auto tsimplex_id : result) {
                    double dis;
                    BoxVector tcloset_point;
                    Eigen::Vector3d tbarycentric_coordinates;
                    Eigen::Matrix<double, 1, 3> P;
                    P(0, 0) = xyz.x();
                    P(0, 1) = xyz.y();
                    P(0, 2) = xyz.z();

                    this->point_simplex_distance(P,
                                                 tree_data_array_[tsimplex_id].simplex,
                                                 dis,
                                                 tcloset_point,
                                                 tbarycentric_coordinates);
                    if (distance > dis) {
                        distance = dis;
                        barycentric_coordinates = tbarycentric_coordinates;
                        simplex_id = tsimplex_id;
                        closet_point = tcloset_point;
                    }
                }
                break;
            }
        }
        return simplex_id;
    }

    size_t queryNearestTriangleOnce(const BoxVector &xyz,
                                    size_t &simplex_id,
                                    double &distance,
                                    BoxVector &closet_point,
                                    Eigen::Vector3d &barycentric_coordinates,
                                    const double reference_box_len = -1,
                                    const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        // 检查树是否为空
        if (tree_data_array_.empty() || tree_node_array_.empty()) {
            throw std::runtime_error("Tree is empty!");
            return 0;
        }

        // 初始化搜索范围和距离
        distance = std::numeric_limits<double>::max();
        double query_length = (reference_box_len > 0) ? reference_box_len : diag_len_of_box_ * 1e-4;
        assert(query_length > 0);

        // 第一次搜索（最小半径）
        std::array<double, 6> box;
        for (int i = 0; i < 3; i++) {
            box[i] = xyz(i) - query_length;
            box[3 + i] = xyz(i) + query_length;
        }

        std::vector<size_t> result;
        this->query(box, result, hint_id);

        // 如果最小半径内没有结果，直接返回
        if (result.empty()) {
            simplex_id = -1;                               // 标记无效ID
            distance = std::numeric_limits<double>::max(); // 标记无效距离
            return simplex_id;
        }

        // 如果有结果，继续计算最近三角形
        for (auto tsimplex_id : result) {
            double dis;
            BoxVector tcloset_point;
            Eigen::Vector3d tbarycentric_coordinates;
            Eigen::Matrix<double, 1, 3> P;
            P << xyz.x(), xyz.y(), xyz.z();

            this->point_simplex_distance(P,
                                         tree_data_array_[tsimplex_id].simplex,
                                         dis,
                                         tcloset_point,
                                         tbarycentric_coordinates);

            if (dis < distance) {
                distance = dis;
                simplex_id = tsimplex_id;
                closet_point = tcloset_point;
                barycentric_coordinates = tbarycentric_coordinates;
            }

            if (distance == 0) {
                break; // 精确匹配，提前退出
            }
        }
        return simplex_id;
    }

    // temp 2025.07.31
    size_t queryNearestTriangle(
        const BoxVector &xyz,                     // 输入：查询点的坐标
        size_t &simplex_id,                       // 输出：最近三角形的ID
        double &distance,                         // 输出：到最近三角形的距离
        BoxVector &closet_point,                  // 输出：最近点在三角形上的位置
        Eigen::Vector3d &barycentric_coordinates, // 输出：最近点的重心坐标
        const Eigen::Vector3d &normal,            // 输入：查询点的法向量
        const double search_radius,               // 输入：搜索半径
        const size_t &hint_id = (std::numeric_limits<size_t>::max)())  // 可选：提示ID
    {
        const size_t NOT_FOUND = (std::numeric_limits<size_t>::max)(); // 特殊返回值
        const double EPSILON = search_radius * 1e-4;                   // 容差设置为搜索半径的1e-4

        if (tree_data_array_.empty() || tree_node_array_.empty()) {
            throw std::runtime_error("Tree is empty!");
            return NOT_FOUND;
        }

        distance = std::numeric_limits<double>::max();
        simplex_id = NOT_FOUND; // 初始化为未找到状态
        double query_length = search_radius;
        assert(query_length > 0);

        std::vector<size_t> result;

        // 构建初始查询包围盒
        std::array<double, 6> box;
        for (int i = 0; i < 3; i++) {
            box[i] = xyz(0, i) - query_length;
            box[3 + i] = xyz(0, i) + query_length;
        }

        // 执行八叉树查询
        result.clear();
        this->query(box, result, hint_id);

        // 筛选符合条件的三角形
        for (auto tsimplex_id : result) {
            double dis;
            BoxVector tcloset_point;
            Eigen::Vector3d tbarycentric_coordinates;
            Eigen::Matrix<double, 1, 3> P;
            P(0, 0) = xyz.x();
            P(0, 1) = xyz.y();
            P(0, 2) = xyz.z();

            this->point_simplex_distance(P,
                                         tree_data_array_[tsimplex_id].simplex,
                                         dis,
                                         tcloset_point,
                                         tbarycentric_coordinates);

            // 排除查询点所在三角形（距离小于容差）
            if (dis < EPSILON) {
                continue;
            }

            // 检查距离是否在搜索半径内
            if (dis > search_radius) {
                continue;
            }

            // 计算查询点到重心的向量
            Eigen::Vector3d xyz_ = P.transpose();
            Eigen::Vector3d vec_to_centroid = tcloset_point.transpose() - xyz_;

            // 计算向量与法向量的夹角
            double cos_angle = vec_to_centroid.normalized().dot(normal.normalized());
            double angle = std::acos(std::min(std::max(cos_angle, -1.0), 1.0)) * 180.0 / 3.1415926;

            // 检查角度条件 (0-45度或135-180度)
            bool angle_ok = (angle <= 10 || angle >= 170.0);

            // 如果满足所有条件且距离更近，更新结果
            if (angle_ok && distance > dis) {
                distance = dis;
                barycentric_coordinates = tbarycentric_coordinates;
                simplex_id = tsimplex_id;
                closet_point = tcloset_point;
                // return simplex_id;
            }
        }
        return simplex_id; // 如果没有找到，返回NOT_FOUND
    }

    struct POINT {
        size_t index;
        double dis;
    };

    POINT queryNearestPoint(const Eigen::Vector3d &query_point)
    {
        if (tree_data_array_.empty()) {
            return {std::numeric_limits<size_t>::max(), std::numeric_limits<double>::max()};
        }

        size_t nearest_idx = std::numeric_limits<size_t>::max();
        double min_dist = std::numeric_limits<double>::max();

        std::function<void(size_t)> search_node = [&](size_t node_id) {
            const auto &node = tree_node_array_[node_id];

            // 计算 query_point 到当前包围盒的距离（AABB）
            double node_min_dist_sq = 0;
            for (int i = 0; i < 3; ++i) {
                double v = query_point[i];
                double min_b = node.box[i];
                double max_b = node.box[i + 3];
                if (v < min_b) {
                    node_min_dist_sq += (min_b - v) * (min_b - v);
                } else if (v > max_b) {
                    node_min_dist_sq += (v - max_b) * (v - max_b);
                }
            }

            if (node_min_dist_sq >= min_dist * min_dist) {
                return; // 剪枝：不可能更近，跳过该节点
            }

            if (node.isLeafNode()) {
                for (size_t data_idx : node.datas) {
                    Eigen::Vector3d pt = tree_data_array_[data_idx].simplex.row(0).transpose();
                    double dist = (pt - query_point).norm();
                    if (dist < min_dist) {
                        min_dist = dist;
                        nearest_idx = tree_data_array_[data_idx].id;
                    }
                }
            } else {
                // 提前评估子节点到查询点的距离，用于剪枝优化搜索顺序
                std::vector<std::pair<double, size_t>> child_order;
                for (size_t cid : node.children) {
                    if (cid == std::numeric_limits<size_t>::max()) {
                        continue;
                    }
                    const auto &child = tree_node_array_[cid];

                    double child_dist_sq = 0;
                    for (int i = 0; i < 3; ++i) {
                        double v = query_point[i];
                        double min_b = child.box[i];
                        double max_b = child.box[i + 3];
                        if (v < min_b) {
                            child_dist_sq += (min_b - v) * (min_b - v);
                        } else if (v > max_b) {
                            child_dist_sq += (v - max_b) * (v - max_b);
                        }
                    }
                    child_order.emplace_back(child_dist_sq, cid);
                }

                std::sort(child_order.begin(), child_order.end()); // 优先访问更近的子节点

                for (const auto &pair : child_order) {
                    if (pair.first < min_dist * min_dist) {
                        search_node(pair.second);
                    }
                }
            }
        };

        search_node(0); // 从根节点开始

        return {nearest_idx, min_dist};
    }

    POINT queryNearestPoint(const Eigen::Vector3d &query_point,
                            const double reference_box_len,
                            const size_t &hint_id = (std::numeric_limits<size_t>::max)())
    {
        if (tree_data_array_.empty() || tree_node_array_.empty()) {
            return {std::numeric_limits<size_t>::max(), std::numeric_limits<double>::max()};
        }

        size_t nearest_idx = std::numeric_limits<size_t>::max();
        double min_dist = std::numeric_limits<double>::max();

        // 初始化搜索范围
        double query_length = reference_box_len;
        if (query_length <= 0) {
            query_length = diag_len_of_box_ * 1e-4; // 默认初始搜索范围
        }
        assert(query_length > 0);

        // 逐步扩大搜索范围直到找到最近点
        while (min_dist > 2 * query_length) {
            query_length *= 2; // 扩大搜索范围

            // 构建当前搜索范围的包围盒
            std::array<double, 6> box;
            for (int i = 0; i < 3; ++i) {
                box[i] = query_point[i] - query_length;
                box[i + 3] = query_point[i] + query_length;
            }

            // 查询当前范围内的候选点
            std::vector<size_t> candidates;
            this->query(box, candidates, hint_id);

            // 检查候选点
            for (auto candidate_id : candidates) {
                const auto &data = tree_data_array_[candidate_id];
                Eigen::Vector3d pt = data.simplex.row(0).transpose();
                double dist = (pt - query_point).norm();

                if (dist < min_dist) {
                    min_dist = dist;
                    nearest_idx = data.id;
                }

                // 如果找到精确匹配，提前返回
                if (min_dist == 0) {
                    return {nearest_idx, min_dist};
                }
            }

            // 如果有候选点但距离仍大于0，调整搜索范围
            if (!candidates.empty() && min_dist > 0) {
                query_length = min_dist;
                // 用新范围再次查询
                for (int i = 0; i < 3; ++i) {
                    box[i] = query_point[i] - query_length;
                    box[i + 3] = query_point[i] + query_length;
                }
                candidates.clear();
                this->query(box, candidates, hint_id);

                for (auto candidate_id : candidates) {
                    const auto &data = tree_data_array_[candidate_id];
                    Eigen::Vector3d pt = data.simplex.row(0).transpose();
                    double dist = (pt - query_point).norm();

                    if (dist < min_dist) {
                        min_dist = dist;
                        nearest_idx = data.id;
                    }
                }
                break;
            }
        }

        return {nearest_idx, min_dist};
    }

    void test()
    {
        for (auto i : tree_node_array_) {
            if (i.isLeafNode()) {
                std::cout << "id=" << i.id << " father id=" << i.fatherid
                          << " size=" << i.datas.size() << " " << std::endl;
            }
        }
        std::cout << "hello world!" << std::endl;
    }

    std::vector<std::vector<DerivedV>> getTriInstance()
    {
        std::vector<std::vector<DerivedV>> ans;
        for (int i = 0; i < tree_node_array_.size(); i++) {
            if (tree_node_array_[i].isLeafNode() && tree_node_array_[i].datas.size()) {
                ans.push_back(std::vector<DerivedV>());
                for (int j = 0; j < tree_node_array_[i].datas.size(); j++) {
                    ans.back().push_back(tree_data_array_[tree_node_array_[i].datas[j]].simplex);
                }
            }
        }
        return ans;
    }

    std::vector<std::vector<std::pair<size_t, BoundingBox>>> getInstance()
    {
        std::vector<std::vector<std::pair<size_t, BoundingBox>>> ans;
        for (int i = 0; i < tree_node_array_.size(); i++) {
            if (tree_node_array_[i].isLeafNode() && tree_node_array_[i].datas.size()) {
                ans.push_back(std::vector<std::pair<size_t, BoundingBox>>());
                for (int j = 0; j < tree_node_array_[i].datas.size(); j++) {
                    ans.back().push_back(
                        std::make_pair(tree_node_array_[i].datas[j],
                                       tree_data_array_[tree_node_array_[i].datas[j]].box));
                }
            }
        }
        return ans;
    }

    std::vector<std::vector<std::pair<DerivedV, BoundingBox>>> getInstance2()
    {
        std::vector<std::vector<std::pair<DerivedV, BoundingBox>>> ans;
        for (int i = 0; i < tree_node_array_.size(); i++) {
            if (tree_node_array_[i].isLeafNode() && tree_node_array_[i].datas.size()) {
                ans.push_back(std::vector<std::pair<DerivedV, BoundingBox>>());
                for (int j = 0; j < tree_node_array_[i].datas.size(); j++) {
                    ans.back().push_back(
                        std::make_pair(tree_data_array_[tree_node_array_[i].datas[j]].simplex,
                                       tree_data_array_[tree_node_array_[i].datas[j]].box));
                }
            }
        }
        return ans;
    }

    template <typename Derivedp,
              typename DerivedPV,
              typename DerivedEle,
              typename Derivedsqr_d,
              typename Derivedc,
              typename Derivedb>
    void point_simplex_distance(const Eigen::MatrixBase<Derivedp> &p,
                                const std::vector<DerivedPV> &V,
                                const std::vector<DerivedEle> &Ele,
                                const typename DerivedEle::Index primitive,
                                Derivedsqr_d &sqr_d,
                                Eigen::MatrixBase<Derivedc> &c,
                                Eigen::PlainObjectBase<Derivedb> &bary)
    {
        typedef typename Derivedp::Scalar Scalar;
        typedef typename Eigen::Matrix<Scalar, 1, Derivedp::ColsAtCompileTime> Vector;
        typedef Vector Point;
        // typedef Derivedb BaryPoint;
        typedef Eigen::Matrix<typename Derivedb::Scalar, 1, 3> BaryPoint;

        const auto &Dot = [](const Point &a, const Point &b) -> Scalar { return a.dot(b); };
        // Real-time collision detection, Ericson, Chapter 5
        const auto &ClosestBaryPtPointTriangle =
            [&Dot](Point p, Point a, Point b, Point c, BaryPoint &bary_out) -> Point {
            // Check if P in vertex region outside A
            Vector ab = b - a;
            Vector ac = c - a;
            Vector ap = p - a;
            Scalar d1 = Dot(ab, ap);
            Scalar d2 = Dot(ac, ap);
            if (d1 <= 0.0 && d2 <= 0.0) {
                // barycentric coordinates (1,0,0)
                bary_out << 1, 0, 0;
                return a;
            }
            // Check if P in vertex region outside B
            Vector bp = p - b;
            Scalar d3 = Dot(ab, bp);
            Scalar d4 = Dot(ac, bp);
            if (d3 >= 0.0 && d4 <= d3) {
                // barycentric coordinates (0,1,0)
                bary_out << 0, 1, 0;
                return b;
            }
            // Check if P in edge region of AB, if so return projection of P onto AB
            Scalar vc = d1 * d4 - d3 * d2;
            if (a != b) {
                if (vc <= 0.0 && d1 >= 0.0 && d3 <= 0.0) {
                    Scalar v = d1 / (d1 - d3);
                    // barycentric coordinates (1-v,v,0)
                    bary_out << 1 - v, v, 0;
                    return a + v * ab;
                }
            }
            // Check if P in vertex region outside C
            Vector cp = p - c;
            Scalar d5 = Dot(ab, cp);
            Scalar d6 = Dot(ac, cp);
            if (d6 >= 0.0 && d5 <= d6) {
                // barycentric coordinates (0,0,1)
                bary_out << 0, 0, 1;
                return c;
            }
            // Check if P in edge region of AC, if so return projection of P onto AC
            Scalar vb = d5 * d2 - d1 * d6;
            if (vb <= 0.0 && d2 >= 0.0 && d6 <= 0.0) {
                Scalar w = d2 / (d2 - d6);
                // barycentric coordinates (1-w,0,w)
                bary_out << 1 - w, 0, w;
                return a + w * ac;
            }
            // Check if P in edge region of BC, if so return projection of P onto BC
            Scalar va = d3 * d6 - d5 * d4;
            if (va <= 0.0 && (d4 - d3) >= 0.0 && (d5 - d6) >= 0.0) {
                Scalar w = (d4 - d3) / ((d4 - d3) + (d5 - d6));
                // barycentric coordinates (0,1-w,w)
                bary_out << 0, 1 - w, w;
                return b + w * (c - b);
            }
            // P inside face region. Compute Q through its barycentric coordinates
            // (u,v,w)
            Scalar denom = 1.0 / (va + vb + vc);
            Scalar v = vb * denom;
            Scalar w = vc * denom;
            bary_out << 1.0 - v - w, v, w;
            return a + ab * v + ac * w; // = u*a + v*b + w*c, u = va * denom = 1.0-v-w
        };

        assert(Ele[0].cols() <= 3 && "Only simplices up to triangles are considered");

        assert((Derivedb::RowsAtCompileTime == 1 || Derivedb::ColsAtCompileTime == 1) &&
               "bary must be Eigen Vector or Eigen RowVector");
        assert(((Derivedb::RowsAtCompileTime == -1 || Derivedb::ColsAtCompileTime == -1) ||
                (Derivedb::RowsAtCompileTime == Ele[0].rows() ||
                 Derivedb::ColsAtCompileTime == Ele[0].rows())) &&
               "bary must be Dynamic or size of Ele.cols()");

        BaryPoint tmp_bary;
        c = (const Derivedc &)ClosestBaryPtPointTriangle(
            p,
            V[Ele[primitive](0)],
            // modulo is a HACK to handle points, segments and triangles. Because of
            // this, we need 3d buffer for bary
            V[Ele[primitive](1 % Ele[0].cols())],
            V[Ele[primitive](2 % Ele[0].cols())],
            tmp_bary);
        bary.resize(Derivedb::RowsAtCompileTime == 1 ? 1 : Ele[0].cols(),
                    Derivedb::ColsAtCompileTime == 1 ? 1 : Ele[0].cols());
        bary.head(Ele[0].cols()) = tmp_bary.head(Ele[0].cols());
        sqr_d = (p - c).norm();
    }

    template <typename Derivedp,
              typename DerivedPV,
              typename Derivedsqr_d,
              typename Derivedc,
              typename Derivedb>
    void point_simplex_distance(const Eigen::MatrixBase<Derivedp> &p,
                                const DerivedPV &V,
                                Derivedsqr_d &sqr_d,
                                Eigen::MatrixBase<Derivedc> &c,
                                Eigen::PlainObjectBase<Derivedb> &bary)
    {
        typedef typename Derivedp::Scalar Scalar;
        typedef typename Eigen::Matrix<Scalar, 1, Derivedp::ColsAtCompileTime> Vector;
        typedef Vector Point;
        // typedef Derivedb BaryPoint;
        typedef Eigen::Matrix<typename Derivedb::Scalar, 1, 3> BaryPoint;

        const auto &Dot = [](const Point &a, const Point &b) -> Scalar { return a.dot(b); };
        // Real-time collision detection, Ericson, Chapter 5
        const auto &ClosestBaryPtPointTriangle = [&Dot](const Point p,
                                                        const Point a,
                                                        const Point b,
                                                        const Point c,
                                                        BaryPoint &bary_out) -> Point {
            // Check if P in vertex region outside A
            Vector ab = b - a;
            Vector ac = c - a;
            Vector ap = p - a;
            Scalar d1 = Dot(ab, ap);
            Scalar d2 = Dot(ac, ap);
            if (d1 <= 0.0 && d2 <= 0.0) {
                // barycentric coordinates (1,0,0)
                bary_out << 1, 0, 0;
                return a;
            }
            // Check if P in vertex region outside B
            Vector bp = p - b;
            Scalar d3 = Dot(ab, bp);
            Scalar d4 = Dot(ac, bp);
            if (d3 >= 0.0 && d4 <= d3) {
                // barycentric coordinates (0,1,0)
                bary_out << 0, 1, 0;
                return b;
            }
            // Check if P in edge region of AB, if so return projection of P onto AB
            Scalar vc = d1 * d4 - d3 * d2;
            if (a != b) {
                if (vc <= 0.0 && d1 >= 0.0 && d3 <= 0.0) {
                    Scalar v = d1 / (d1 - d3);
                    // barycentric coordinates (1-v,v,0)
                    bary_out << 1 - v, v, 0;
                    return a + v * ab;
                }
            }
            // Check if P in vertex region outside C
            Vector cp = p - c;
            Scalar d5 = Dot(ab, cp);
            Scalar d6 = Dot(ac, cp);
            if (d6 >= 0.0 && d5 <= d6) {
                // barycentric coordinates (0,0,1)
                bary_out << 0, 0, 1;
                return c;
            }
            // Check if P in edge region of AC, if so return projection of P onto AC
            Scalar vb = d5 * d2 - d1 * d6;
            if (vb <= 0.0 && d2 >= 0.0 && d6 <= 0.0) {
                Scalar w = d2 / (d2 - d6);
                // barycentric coordinates (1-w,0,w)
                bary_out << 1 - w, 0, w;
                return a + w * ac;
            }
            // Check if P in edge region of BC, if so return projection of P onto BC
            Scalar va = d3 * d6 - d5 * d4;
            if (va <= 0.0 && (d4 - d3) >= 0.0 && (d5 - d6) >= 0.0) {
                Scalar w = (d4 - d3) / ((d4 - d3) + (d5 - d6));
                // barycentric coordinates (0,1-w,w)
                bary_out << 0, 1 - w, w;
                return b + w * (c - b);
            }
            // P inside face region. Compute Q through its barycentric coordinates
            // (u,v,w)
            Scalar denom = 1.0 / (va + vb + vc);
            Scalar v = vb * denom;
            Scalar w = vc * denom;
            bary_out << 1.0 - v - w, v, w;
            return a + ab * v + ac * w; // = u*a + v*b + w*c, u = va * denom = 1.0-v-w
        };

        assert(DerivedV::RowsAtCompileTime <= 3 && "Only simplices up to triangles are considered");

        assert((Derivedb::RowsAtCompileTime == 1 || Derivedb::ColsAtCompileTime == 1) &&
               "bary must be Eigen Vector or Eigen RowVector");
        assert(((Derivedb::RowsAtCompileTime == -1 || Derivedb::ColsAtCompileTime == -1) ||
                (Derivedb::RowsAtCompileTime == DerivedV::RowsAtCompileTime ||
                 Derivedb::ColsAtCompileTime == DerivedV::RowsAtCompileTime)) &&
               "bary must be Dynamic or size of Ele.cols()");

        BaryPoint tmp_bary;
        c = (const Derivedc &)ClosestBaryPtPointTriangle(
            p,
            V.row(0),
            // modulo is a HACK to handle points, segments and triangles. Because of
            // this, we need 3d buffer for bary
            V.row(1 % DerivedV::RowsAtCompileTime),
            V.row(2 % DerivedV::RowsAtCompileTime),
            tmp_bary);
        bary.resize(Derivedb::RowsAtCompileTime == 1 ? 1 : DerivedV::RowsAtCompileTime,
                    Derivedb::ColsAtCompileTime == 1 ? 1 : DerivedV::RowsAtCompileTime);
        bary.head(DerivedV::RowsAtCompileTime) = tmp_bary.head(DerivedV::RowsAtCompileTime);
        sqr_d = (p - c).norm();
    }

protected:
    inline size_t getHashNum(const Data &data, const BoundingBox &box_centor) const
    {
        return getHashNum(data.box, box_centor);
    }
    inline size_t getHashNum(const BoundingBox &box, const BoundingBox &box_centor) const
    {
        size_t hash_num = 0;
        size_t hash_id = 1;
        for (int i = 0; i < DIM; i++) {
            if (box[i] < box_centor[i]) {
                hash_num |= hash_id;
            }
            hash_id <<= 1;
            if (box[i + DIM] >= box_centor[i]) {
                hash_num |= hash_id;
            }
            hash_id <<= 1;
        }
        return hash_num;
    }
    void queryRecursion(const BoundingBox &box,
                        const size_t &node_id,
                        std::vector<size_t> &result) const
    {
        auto &coord_center = tree_node_array_[node_id].coordcentor;
        if (tree_node_array_[node_id].isLeafNode()) {
            for (auto i : tree_node_array_[node_id].datas) {
                auto &currunt_box = tree_data_array_[i].box;
                size_t j = 0;

                for (; j < DerivedV::ColsAtCompileTime; j++) {
                    if (currunt_box[j] > box[j + DIM] || currunt_box[j + DIM] < box[j]) {
                        break;
                    }
                }
                if (j == DerivedV::ColsAtCompileTime) {
                    result.push_back(i);
                }
            }
        } else {
            for (int i = 0; i < hash_array.size(); i++) {
                auto data_hash = getHashNum(box, coord_center);

                if (!((~data_hash) & hash_array[i])) { // if intersected
                    queryRecursion(box, tree_node_array_[node_id].children[i], result);
                }
            }
        }
    }
    /**
     * @brief 递归查询射线和包围盒求交
     *
     * @param[in] ori
     * @param[in] dir
     * @param[in] node_id
     * @param[out] result
     * @author XuJianqi (solaxjq@163.com)
     * @date 2025-06-16
     * @copyright Copyright (c) 2025
     */
    void queryRecursion(const BoxVector ori,
                        const BoxVector dir,
                        const size_t &node_id,
                        std::vector<size_t> &result) const
    {
        auto &cur_bounding_box = tree_node_array_[node_id].box;
        if (ray_bounding_box_intersect(ori, dir, cur_bounding_box)) {
            if (tree_node_array_[node_id].isLeafNode()) {
                for (auto i : tree_node_array_[node_id].datas) {
                    result.push_back(i);
                }
            } else {
                for (int i = 0; i < hash_array.size(); i++) {
                    queryRecursion(ori, dir, tree_node_array_[node_id].children[i], result);
                }
            }
        }
    }
    /**
     * @brief 递归查询射线和包围盒求交，并计算最近三角形id
     *
     * @param[in] ori
     * @param[in] dir
     * @param[in] node_id
     * @param[out] distance
     * @param[out] hit_id 最近三角形id, -1表示没有相交
     */
    void queryRecursion(const BoxVector &ori,
                        const BoxVector &dir,
                        const size_t &node_id,
                        double &distance,
                        size_t &hit_id) const
    {
        auto &cur_bounding_box = tree_node_array_[node_id].box;
        double cur_distance = std::numeric_limits<double>::infinity();
        hit_id = -1;
        if (ray_bounding_box_intersect(ori, dir, cur_bounding_box, cur_distance) &&
            cur_distance < distance) {
            if (tree_node_array_[node_id].isLeafNode()) {
                for (auto i : tree_node_array_[node_id].datas) {
                    if (DerivedV::RowsAtCompileTime == 3) {
                        double t, u, v;
                        if (rayTriangleIntersect(ori, dir, i, t, u, v) && distance > t) {
                            hit_id = i;
                            distance = t;
                        }
                    } else {
                        // TODO:
                    }
                    // distance = std::min(distance, cur_distance);
                }
            } else {
                for (int i = 0; i < hash_array.size(); i++) {
                    queryRecursion(ori,
                                   dir,
                                   tree_node_array_[node_id].children[i],
                                   distance,
                                   hit_id);
                }
            }
        }
    }
    void removeRecursion(const size_t &simplex_id, const size_t &node_id)
    {
        Data &data = (tree_data_array_[simplex_id]);
        auto &coord_center = tree_node_array_[node_id].coordcentor;
        if (tree_node_array_[node_id].isLeafNode()) {
            for (auto it = tree_node_array_[node_id].datas.begin();
                 it != tree_node_array_[node_id].datas.end();
                 it++) {
                if (*it == simplex_id) {
                    tree_node_array_[node_id].datas.erase(it);
                    break;
                }
            }
        } else {
            for (int i = 0; i < hash_array.size(); i++) {
                auto data_hash = getHashNum(data, coord_center);

                if (!((~data_hash) & hash_array[i])) { // if intersected
                    removeRecursion(simplex_id, tree_node_array_[node_id].children[i]);
                }
            }
        }
    }

protected:
    void insert(const size_t &simplex_id, const size_t &node_id)
    {
        if (tree_node_array_[node_id].isLeafNode()) {
            tree_node_array_[node_id].datas.push_back(simplex_id);

            if (tree_node_array_[node_id].datas.size() > kMaxAllowedNodeDataSize &&
                tree_node_array_[node_id].depth < kMaxAllowedTreeHeight &&
                tree_node_array_.size() <
                    tree_data_array_.size() / 2) { // if decomposition is needed
                size_t child_id = tree_node_array_.size();
                std::vector<size_t> data_hashs;
                for (auto j = 0; j < tree_node_array_[node_id].datas.size(); j++) {
                    data_hashs.push_back(
                        getHashNum(tree_data_array_[tree_node_array_[node_id].datas[j]],
                                   tree_node_array_[node_id].coordcentor));
                }
                for (int i = 0; i < hash_array.size(); i++) {
                    tree_node_array_[node_id].children.push_back(child_id + i);
                    tree_node_array_.push_back(
                        TreeNode(child_id + i, node_id, BoundingBox())); ///> add box
                    tree_node_array_.back().depth = tree_node_array_[node_id].depth + 1;
                }
                for (int i = 0; i < hash_array.size(); i++) {
                    BoundingBox box;
                    size_t hash_num = 1;
                    for (int j = 0; j < DIM; j++) {
                        if (hash_array[i] & hash_num) { ///> construct the box for children
                            box[j] = tree_node_array_[node_id].box[j];
                            box[j + DIM] = tree_node_array_[node_id].coordcentor[j];
                        } else {
                            box[j] = tree_node_array_[node_id].coordcentor[j];
                            box[j + DIM] = tree_node_array_[node_id].box[j + DIM];
                        }
                        hash_num <<= 2;
                    }
                    ///> insert the child node into array
                    tree_node_array_[child_id + i].setbox(box); ///> add box
                                                                ///> insert element

                    for (auto j = 0; j < tree_node_array_[node_id].datas.size(); j++) {
                        if (!((~data_hashs[j]) & hash_array[i])) {
                            insert(tree_node_array_[node_id].datas[j], child_id + i);
                        }
                    }
                }
                tree_node_array_[node_id].datas.clear();
            }
        } else { ///> if the node has children
            auto data_hash =
                getHashNum(tree_data_array_[simplex_id].box, tree_node_array_[node_id].coordcentor);
            for (int i = 0; i < hash_array.size(); i++) {
                if (!((~data_hash) & hash_array[i])) { // if intersected
                    if (beFullyIn(tree_node_array_[tree_node_array_[node_id].children[i]].box,
                                  tree_data_array_[simplex_id].box)) {
                        tree_data_array_[simplex_id].local_hint =
                            tree_node_array_[node_id].children[i];
                    }
                    insert(simplex_id, tree_node_array_[node_id].children[i]);
                }
            }
        }
    }
    /**
     * @brief caculate the hash_array for all octants. For instance, in
     * in Quadtree, 0101 means the southwestern octants, while 1010 means the
     * northeastern octant. in Octree, 010101 means the lower southeastern
     * octants. the example of one octant decomposition scheme:
     * ---------------------
     * |  1001   |   1010  |
     * |-------------------|
     * |  0101   |   0110  |
     * ---------------------
     * @note this function only called in constructive function for once
     */
public:
    void generateChildHash()
    {
        hash_array.fill(0);
        for (int i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            size_t current_size = 1 << i;
            for (int j = 0; j < current_size; j++) {
                hash_array[j + current_size] = hash_array[j] | (1 << (2 * i + 1));
                hash_array[j] = hash_array[j] | (1 << (2 * i));
            }
        }
    }
    /**
     * @ brief whether box1 contain the box2
     */
    inline bool beFullyIn(const BoundingBox &box1, const BoundingBox &box2) const
    {
        for (size_t i = 0; i < DerivedV::ColsAtCompileTime; i++) {
            if (box1[i] > box2[i] || box1[i + DIM] < box2[i + DIM]) {
                return false;
            }
        }
        return true;
    }

    void WriteTreeToVTK(const std::string &filename)
    {
        std::cout << "Write vtk --- " << filename << "\n";
        FILE *vtkFile = fopen(filename.c_str(), "w");

        if (!vtkFile) {
            perror("Unable to open file for writing");
            return;
        }

        // 写入VTK文件头
        fprintf(vtkFile, "# vtk DataFile Version 2.0\n");
        fprintf(vtkFile, "Octree Simplex Data\n");
        fprintf(vtkFile, "ASCII\n");
        fprintf(vtkFile, "DATASET UNSTRUCTURED_GRID\n");

        // 使用集合来避免重复写入同一个data
        std::set<size_t> uniqueDataIndices;
        for (const auto &node : tree_node_array_) {
            uniqueDataIndices.insert(node.datas.begin(), node.datas.end());
        }

        // 计算总点数
        size_t totalPoints = 0;
        for (auto dataIndex : uniqueDataIndices) {
            const auto &data = tree_data_array_[dataIndex];
            totalPoints += data.simplex.rows();
        }

        // 写入点信息
        fprintf(vtkFile, "POINTS %zu float\n", totalPoints);
        for (auto dataIndex : uniqueDataIndices) {
            const auto &data = tree_data_array_[dataIndex];
            for (int i = 0; i < data.simplex.rows(); ++i) {
                fprintf(vtkFile,
                        "%lf %lf %lf\n",
                        data.simplex(i, 0),
                        data.simplex(i, 1),
                        DerivedV::ColsAtCompileTime == 3 ? data.simplex(i, 2) : 0.0);
            }
        }

        // 写入单元信息
        fprintf(vtkFile,
                "CELLS %zu %zu\n",
                uniqueDataIndices.size(),
                uniqueDataIndices.size() * 4); // 每个单元4个值：3（顶点数）+ 顶点索引
        size_t currentPointIdx = 0;
        for (auto dataIndex : uniqueDataIndices) {
            fprintf(vtkFile,
                    "3 %zu %zu %zu\n",
                    currentPointIdx,
                    currentPointIdx + 1,
                    currentPointIdx + 2);
            currentPointIdx += 3;
        }

        // 写入单元类型
        fprintf(vtkFile, "CELL_TYPES %zu\n", uniqueDataIndices.size());
        for (size_t i = 0; i < uniqueDataIndices.size(); ++i) {
            fprintf(vtkFile, "5\n"); // VTK_TRIANGLE
        }

        fclose(vtkFile);
    }

public:
    size_t kMaxAllowedTreeHeight = 15;
    size_t kMaxAllowedNodeDataSize = 80;

    HashArray hash_array;
    std::vector<TreeNode> tree_node_array_;
    std::vector<Data> tree_data_array_;
    double diag_len_of_box_ = 0.0;
};
} // namespace TiGER
