<p align="center">
  <a href="README.md">English</a> | 简体中文
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/bali-framework/bali/master/docs/img/bali.png" alt='bali framework' />
</p>

<p align="center">
    <b>bali-cli</b> 是用于简化 gRPC 服务端和客户端开发的命令行工具
</p>

# bali-cli

<img src="https://img.shields.io/pypi/v/bali-cli" />

简化 gRPC 服务端和客户端开发的命令行工具。

## 环境要求

Python 3.11+

## 命令

### `bali add`
> 将服务添加到 clients 目录，语法为 **bali add {service}**
```bash
# 示例：添加名为 `user` 的服务
bali add user
```

### `bali build`
> 编译当前服务的 protobuf 文件
>
> 旧的 protobuf 路径：<b>/services/rpc/*.proto</b>
>
> 新的 protobuf 路径：<b>/protos/*.proto</b>
```bash
# 示例：在服务根目录下编译
bali build
```

### `bali run`
> `2.5.0` 版本新增
>
> 启动 Bali 应用服务，支持 `http`/`rpc`/`event`
```bash
# 示例：启动 HTTP 服务
bali run http
# 示例：启动 RPC 服务
bali run rpc
# 示例：启动 Event 服务
bali run event
```

### `bali shell`
> `2.5.0` 版本新增
```bash
# 进入 Bali 应用的 shell
bali shell
```

## 相关项目

[![bali](https://github-readme-stats.vercel.app/api/pin/?username=bali-framework&repo=bali)](https://github.com/bali-framework/bali)

## 参与贡献

**开发环境**

```bash
make init
```

```bash
# 初始化示例环境
git submodule update --init --recursive

# 执行 bali 命令
# cd examples/gateway_service && bali add greeter
```

**发布新版本**

创建版本标签：

```bash
git tag -a v0.1.0
```

将标签推送到远程仓库：

```bash
git push --tags
```

**查看测试报告**

```bash
make test
```
