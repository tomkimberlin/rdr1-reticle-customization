"""Original still for the Display list. Coordinates are local to the sample."""

from struct import pack


def landscape(movie):
    # One solid-fill vector at native scale. All its triangles are static.
    # A pale sky meets the shadowed ridge across the reticle center.
    colors, path = [], bytearray()
    left, right, top, bottom = -116, 116, -66, 66

    def paint(rgb, *strips):
        points = []
        for strip in strips:
            for a, b in zip(strip, strip[1:]):
                x, y, z = a
                u, v, w = b
                if y != z:
                    points.extend(((x, y), (u, v), (x, z)))
                if v != w:
                    points.extend(((u, v), (x, z), (u, w)))
        colors.append(0xFF000000 | rgb)
        # Begin and switch flat fills as in native list symbols 70 and 28.
        if len(colors) == 1:
            path.extend(pack("<4I", 4, 1, 4, 0))
        elif len(colors) == 2:
            path.extend(pack("<4I", 5, 0, 4, 2))
        else:
            path.extend(pack("<2I", 4, len(colors)))
        path.extend(pack("<II", 7, len(points)))
        for x, y in points:
            path.extend(pack("<ff", x * 20, y * 20))

    def ridge(color, *points):
        paint(color, [(x, y, bottom) for x, y in points])

    # Bands of atmospheric haze and two banks of sunlit cloud.
    for i in range(22):
        color = sum(round(a + (b - a) * i / 21) << shift for a, b, shift in (
            (98, 237, 16), (158, 233, 8), (200, 221, 0)))
        y = top + i * 4
        paint(color, [(left, y, y + 4), (right, y, y + 4)])
    paint(0xE2ECEE,
          [(-116,-46,-39),(-101,-48,-38),(-89,-52,-39),(-80,-51,-39),
           (-74,-46,-40),(-61,-45,-41),(-57,-43,-41),(-38,-41,-41)],
          [(14,-26,-26),(44,-29,-26),(56,-34,-26),(69,-33,-26),
           (76,-31,-26),(89,-34,-26),(99,-32,-26),(116,-30,-25)])
    paint(0xFFF4DD, [(-45,-21,-21),(-27,-23,-21),(-24,-22,-21),(-12,-21,-21)],
          [(64,-43,-43),(92,-45,-43),(102,-48,-43),(116,-47,-42)])
    ridge(0xB79584, (-116,5),(-94,-2),(-85,-5),(-76,-5),(-71,-9),(-69,-18),
          (-65,-21),(-53,-21),(-52,-17),(-50,-17),(-49,-7),(-40,-2),
          (-34,-3),(-27,1),(-17,4),(-5,7),(29,1),(72,-9),(116,-5))
    ridge(0x856C67, (-116,-10),(-99,-7),(-84,2),(-71,5),(-55,5),(-47,10),
          (-13,8),(18,1),(43,-6),(58,-8),(63,-17),(65,-18),(66,-25),
          (84,-24),(87,-17),(90,-16),(92,-7),(116,-12))
    bounds = tuple(v * 20 for v in (left, top, right, bottom))
    distant = movie.shape(colors, path + bytes(4), bounds)
    colors, path = [], bytearray()
    ridge(0x454553, (-116,12),(-92,8),(-74,10),(-59,14),(-36,14),(-28,11),
          (-19,10),(-8,5),(-3,2),(3,-2),(15,-3),(23,-6),(41,-7),
          (58,-4),(72,-5),(76,-11),(97,-9),(116,-16))
    ridge(0x302F38, (-116,17),(-90,22),(-68,27),(-50,25),(-43,29),(-28,24),
          (-6,16),(10,15),(24,10),(56,7),(79,11),(100,5),(116,7))
    ridge(0x1D2029, (-116,19),(-105,16),(-90,19),(-75,30),(-61,32),
          (-30,42),(-16,43),(7,41),(33,34),(64,22),(81,23),(106,13),(116,11))
    paint(0x14191E, [(-97,41,41),(-91,33,42),(-83,32,44),(-79,24,44),
          (-78,31,44),(-72,28,44),(-70,35,44),(-40,44,44)],
          [(-88,21,24),(-84,21,25),(-79,25,28)],
          [(-88,13,22),(-86,12,23),(-84,13,23)],
          [(-82,1,40),(-80,-1,40),(-78,1,40)],
          [(-79,16,19),(-74,13,18),(-72,13,15)],
          [(-75,7,16),(-73,6,16),(-72,7,15)])
    ridge(0x14191E, (-116,28),(-95,36),(-81,32),(-68,40),(-25,50),
          (3,54),(31,53),(47,43),(76,38),(96,28),(116,23))
    return distant, movie.shape(colors, path + bytes(4), bounds)
