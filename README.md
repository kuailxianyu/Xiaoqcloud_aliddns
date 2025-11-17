# Xiaoqcloud_aliddns
## 概述

本API用于更新小Q云数据二级域名基于阿里云DNS解析的产品，支持A记录和AAAA记录的动态更新。
请提交工单联系客服开通默认不开通
aliddnsapp_demo.py 为Windows端DDNS客户端示例代码 可二次开发

## 接口地址

```
POST /api.php
```

## 请求参数

| 参数名 | 类型 | 必需 | 描述 |
|--------|------|------|------|
| record_id | string | 是 | 阿里云解析记录ID |
| type | string | 是 | 解析类型，支持A或AAAA |
| value | string | 是 | 解析值，IPv4或IPv6地址 |
| timestamp | int | 是 | Unix时间戳，用于防止重放攻击 |
| sign | string | 是 | 签名，用于验证请求合法性 |

## 签名算法

签名使用MD5算法，计算方式如下：

```
sign = MD5(record_id + type + value + timestamp + key)
```

其中key是域名产品详细信息里的密码。

## 请求示例

```bash
curl -X POST "https://your-domain.com/api.php" \
  -d "record_id=1234567890" \
  -d "type=A" \
  -d "value=192.168.1.1" \
  -d "timestamp=1640995200" \
  -d "sign=abc123def456"
```

## 响应格式

API返回JSON格式的响应：

```json
{
  "code": 0,
  "msg": "修改成功",
  "data": {
    // 阿里云API返回的原始数据
  }
}
```

## 错误码

| 错误码 | 描述 |
|--------|------|
| 0 | 成功 |
| 400 | 缺少必要参数 |
| 401 | type只支持A或AAAA |
| 402 | 域名ID无效 |
| 403 | Value格式错误 |
| 404 | 签名验证失败 |
| 405 | timestamp过期或不合法 |
| 500 | 阿里云API请求失败 |

## 安全机制

1. **签名验证**：所有请求必须包含有效的签名
2. **时间戳验证**：请求时间戳必须在当前时间的±5分钟内
3. **IP格式验证**：对A记录验证IPv4格式，对AAAA记录验证IPv6格式
4. **域名ID验证**：只允许使用已注册的域名ID

## 使用流程

1. 从数据库获取对应ymid的key
2. 准备请求参数（record_id, type, value, timestamp）
3. 使用MD5算法计算签名
4. 发送POST请求到API
5. 解析响应结果

## 注意事项

1. timestamp参数必须是Unix时间戳格式
2. 签名计算中的所有参数都应使用原始值（不进行URL编码）
3. 请求时间戳与服务器时间差不能超过5分钟
4. type参数不区分大小写，但建议使用大写
