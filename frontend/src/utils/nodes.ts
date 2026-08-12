/** 节点ID → 名称映射（基于种子数据） */
export const NODE_NAMES: Record<number, string> = {
  1: '郴州产业园',
  2: '衡阳松木港',
  3: '株洲北站',
  4: '株洲港',
  5: '湘潭港',
  6: '湘潭九华园',
  7: '长沙霞凝港',
  8: '长沙北站',
  9: '长沙新港',
  10: '岳阳城陵矶',
  11: '岳阳临港园',
  12: '武汉阳逻港',
  13: '九江港',
  14: '芜湖港',
  15: '南京龙潭港',
  16: '上海洋山港',
}

export function getNodeName(id: number | string): string {
  const nid = typeof id === 'string' ? parseInt(id) : id
  return NODE_NAMES[nid] || `节点${nid}`
}
