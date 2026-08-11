"""GA算法单元测试"""
import pytest
from app.engine.chromosome import Chromosome


class TestChromosome:
    def test_create(self):
        c = Chromosome([1, 3, 7, 16], ['rail', 'water', 'road'])
        assert len(c.route) == 4
        assert len(c.modes) == 3
        assert c.fitness == float('inf')

    def test_find_common_nodes(self):
        c1 = Chromosome([1, 3, 7, 10, 16], ['rail', 'water', 'rail', 'road'])
        c2 = Chromosome([1, 5, 7, 12, 16], ['road', 'rail', 'water', 'road'])
        common = c1.find_common_nodes(c2)
        # 共同中间节点: 7 (在c1的索引2位置)
        assert 2 in common

    def test_copy(self):
        c1 = Chromosome([1, 3, 16], ['rail', 'road'])
        c1.fitness = 5000.0
        c2 = c1.copy()
        assert c2.route == [1, 3, 16]
        assert c2.fitness == 5000.0
        c2.route[1] = 5
        assert c1.route[1] == 3  # 深拷贝

    def test_modes_auto_fix(self):
        # modes长度不足时自动补齐
        c = Chromosome([1, 3, 7, 16], ['rail'])
        assert len(c.modes) == 3
        assert c.modes == ['rail', 'road', 'road']

    def test_get_transship_nodes(self):
        c = Chromosome([1, 3, 7, 16], ['rail', 'water', 'road'])
        transship = c.get_transship_nodes()
        assert 3 in transship  # 铁→水换装
        assert 7 in transship  # 水→公换装

    def test_is_valid_empty_graph(self):
        c = Chromosome([1, 2, 3], ['rail', 'road'])
        assert not c.is_valid({})  # 空图不合法
