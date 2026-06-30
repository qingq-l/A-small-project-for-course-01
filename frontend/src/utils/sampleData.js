const products = [
  { name: '蓝牙耳机 Pro', category: '电子产品', price: 300 },
  { name: '运动T恤', category: '服装', price: 90 },
  { name: '保温杯', category: '日用品', price: 100 },
  { name: '手机壳', category: '配件', price: 30 },
  { name: '充电宝', category: '电子产品', price: 150 },
  { name: '数据线', category: '配件', price: 20 },
  { name: '鼠标垫', category: '配件', price: 15 },
  { name: '键盘', category: '电子产品', price: 300 },
  { name: '台灯', category: '日用品', price: 150 },
  { name: '收纳盒', category: '日用品', price: 70 },
  { name: '运动鞋', category: '服装', price: 350 },
  { name: '卫衣', category: '服装', price: 180 },
  { name: '牛肉干', category: '食品', price: 45 },
  { name: '坚果礼盒', category: '食品', price: 88 },
  { name: '有机牛奶', category: '食品', price: 65 },
  { name: '无线鼠标', category: '电子产品', price: 120 },
  { name: '护手霜', category: '日用品', price: 35 },
  { name: '帆布包', category: '配件', price: 55 },
  { name: '休闲短裤', category: '服装', price: 80 },
  { name: '咖啡礼盒', category: '食品', price: 128 }
]

function seededRandom(seed) {
  let s = seed
  return () => {
    s = (s * 16807 + 0) % 2147483647
    return (s - 1) / 2147483646
  }
}

export function generateSampleData(count = 220) {
  const rand = seededRandom(42)
  const data = []

  for (let i = 0; i < count; i++) {
    const product = products[Math.floor(rand() * products.length)]
    const day = Math.floor(rand() * 28) + 1
    const month = Math.floor(rand() * 2) + 5
    const dateStr = `2026-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    const quantity = Math.floor(rand() * 80) + 5
    const amount = quantity * product.price

    data.push({
      '日期': dateStr,
      '商品名称': product.name,
      '品类': product.category,
      '销量': quantity,
      '销售额': amount,
      '单价': product.price
    })
  }

  data.sort((a, b) => b['日期'].localeCompare(a['日期']))
  return data
}

export const sampleColumns = ['日期', '商品名称', '品类', '销量', '销售额', '单价']
