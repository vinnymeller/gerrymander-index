import glob
import math
from collections import defaultdict

import geopandas as gpd
from shapely.geometry import Polygon

STATE_FIPS_TO_NAME = {
    "01": "Alabama",
    "02": "Alaska",
    "04": "Arizona",
    "05": "Arkansas",
    "06": "California",
    "08": "Colorado",
    "09": "Connecticut",
}


def analyzes_shape_overlap(filepath):
    gdf = gpd.read_file(filepath)
    if gdf.crs.is_geographic:
        gdf = gdf.to_crs("ESRI:54009")
    results = []
    for index, shape_row in gdf.iterrows():
        original_geom = shape_row.geometry

        original_area = original_geom.area

        side_length = math.sqrt(original_area)
        centroid = original_geom.centroid

        min_x, min_y = centroid.x - (side_length / 2), centroid.y - (side_length / 2)
        max_x, max_y = centroid.x + (side_length / 2), centroid.y + (side_length / 2)
        square = Polygon(
            [
                (min_x, min_y),
                (min_x, max_y),
                (max_x, max_y),
                (max_x, min_y),
                (min_x, min_y),
            ]
        )
        intersection_geom = original_geom.intersection(square)
        intersection_area = intersection_geom.area
        square_overlap_ratio = intersection_area / original_area

        circle_radius = math.sqrt(original_area / math.pi)
        circle = centroid.buffer(circle_radius)
        intersection_geom = original_geom.intersection(circle)
        intersection_area = intersection_geom.area
        circle_overlap_ratio = intersection_area / original_area

        results.append(
            {
                "original_area_sq_m": original_area,
                "square_overlap_ratio": square_overlap_ratio,
                "circle_overlap_ratio": circle_overlap_ratio,
            }
        )
    results_gdf = gpd.GeoDataFrame(results)
    final_gdf = gdf.join(results_gdf)
    return final_gdf


RATIO_FIELDS = [
    "square_overlap_ratio",
    "circle_overlap_ratio",
]


def get_area_weighted_overlap_ratio(gdf) -> dict[str, float]:
    total_area = gdf["original_area_sq_m"].sum()
    results = {}
    for field in RATIO_FIELDS:
        weighted_overlap = (gdf[field] * gdf["original_area_sq_m"]).sum()
        results[f"area_weighted_{field}"] = weighted_overlap / total_area
    return results


def get_equal_weighted_overlap_ratio(gdf) -> dict[str, float]:
    results = {}
    for field in RATIO_FIELDS:
        mean_overlap = gdf[field].mean()
        results[f"mean_{field}"] = mean_overlap
    return results


def get_median_overlap_ratio(gdf) -> dict[str, float]:
    results = {}
    for field in RATIO_FIELDS:
        median_overlap = gdf[field].median()
        results[f"median_{field}"] = median_overlap
    return results


def main():
    shapefiles = glob.glob("districts/*.zip")

    results = defaultdict(list)
    for shape in shapefiles:
        gdf = analyzes_shape_overlap(shape)
        state_name = shape.split("/")[-1].split(".")[0]
        fields = {}
        fields = fields | get_area_weighted_overlap_ratio(gdf)
        fields = fields | get_equal_weighted_overlap_ratio(gdf)
        fields = fields | get_median_overlap_ratio(gdf)
        results["state"].append(state_name)
        for field, value in fields.items():
            results[field].append(value)

    results_gdf = gpd.GeoDataFrame(results)
    results_gdf.to_csv("overlap_results.csv", index=False)


if __name__ == "__main__":
    main()
