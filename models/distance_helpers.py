# -*- coding: utf-8 -*-

import math


class DistanceHelper:
    @staticmethod
    def haversine(lat1, lon1, lat2, lon2):
        """
        Calculate great-circle distance between two points (lat1, lon1) and (lat2, lon2).
        Returns distance in kilometers.
        """
        R = 6371  # Earth radius in kilometers

        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2

        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        distance = R * c
        return distance
