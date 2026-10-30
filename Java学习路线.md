# Java AI 应用开发学习路线

最近更新：2026-10-29

本文是**后置的 Java／Spring 对照层**，不是第二条主就业路线。当前主线始终是[Python 全栈与 AI 应用开发学习路线](学习路线.md)：先完成 Python 企业 IT 服务台 AI 助手、生产部署和求职作品包，再启动 Java。

阶段概念、边界、误用和知识关系见[Java学习知识全景](Java学习知识全景.md)。

> `TODO(JAVA-KNOWLEDGE-J1)`：Python M13 通过后，把 J1 中粒度知识扩展为超细卡片。
> `TODO(SPRING-VERSION-SNAPSHOT)`：J1/J2 启动前核对 Java、Spring Boot、Spring Data JPA、Spring Security、Maven/Gradle 当前版本。
> `TODO(RESOURCE-SELECTION)`：资料选择暂停；学习者提供选择结果后，再回填 Java 主资料。汇总见[TODO 清单](TODO.md)。

## 一、定位与使用原则

1. **启动条件明确**：Python 路线 M13 求职作品包完成后，才启动 J1。LLM 理论补强不阻塞 Java。
2. **目标是对照与扩展**：用现代 Java 和 Spring Boot 复盘 Python 项目中的业务 API、持久化、认证和权限边界，能向面试官解释两套生态的取舍。
3. **不做第二 AI 作品**：不实现 Spring AI 版 RAG、Agent 或完整工作流；仅在 J3 做轻量 Java 调 Python AI 服务或 Spring AI 概念对照。
4. **版本从新但不追新**：启动时核对 Spring Boot 当前稳定版和官方系统要求；现代 Spring Boot 主线按 Java 21 及以上理解（实际以启动时版本快照为准，见[学习资源候选](学习资源候选.md)的版本基线与 `TODO(SPRING-VERSION-SNAPSHOT)`），不回到 Java 8、JSP、Servlet 或旧式 Java EE。
5. **保持精简**：不做微服务、Spring Cloud、Redis、消息队列、Kubernetes、分布式事务和完整企业平台工程。

## 二、路线总览

| 里程碑 | 主题 | 主要成果 | 启动条件 |
|---|---|---|---|
| J1 | Java 语言最小集 | 能用现代 Java 编写并测试命令行 IT 数据工具 | Python M13 通过 |
| J2 | Spring Boot 业务 API | 用 Spring Boot、JPA、Security 复刻精简工单基础能力 | J1 通过 |
| J3 | Java + Python AI 对照 | 能解释 Java 业务后端与 Python AI 服务的协作边界 | J2 通过，Python 服务仍可运行 |

当前状态：路线方向已重构，Java 尚未开始 J1；不因资料已准备而记录学习成果。

候选资源见[学习资源候选](学习资源候选.md)的 J1～J3 部分；启动前再核对 Spring Boot、Java 和相关库的当前版本。

---

## J1 · Java 语言最小集

### 目标

把已有 Python 基础迁移到现代 Java，能读写类型化业务后端代码，并理解 Java 工程、构建和测试方式。

### 学习内容

- 类、接口、组合、包组织、异常和资源释放。
- `List`、`Map`、`Set`、泛型、不可变数据和 `record`。
- `Optional`、空集合、边界值和 defensive copying。
- Lambda、Stream API、日期时间和 JSON 序列化。
- Maven 或 Gradle 任选一个，先用一个，不并行学习两套。
- JUnit 基本测试、参数化测试和断言。

### 项目任务

- 实现命令行 IT 服务台数据工具：读取组织、用户、工单、设备、软件权限的 JSON 数据。
- 支持按组织过滤、按状态统计、查找越权引用、输出摘要报告和保存结果。
- 为核心规则编写 JUnit 测试，覆盖空集合、非法枚举、重复 ID、无效组织和文件读写失败。
- 打印并解释一条 Stream 处理链，与 Python 列表推导或生成器对照。
- 记录 Java 与 Python 在类型、异常、包管理、构建产物和测试组织上的差异。

### 前进条件

- 命令行工具可重复运行，输出能和固定示例数据核对。
- 核心规则测试通过，并能解释每条测试保护的业务约束。
- 能说明 `record`、泛型集合、`Optional` 和 Stream 各自解决的问题。
- 能说明源码、依赖、测试、打包和运行产物的构建流程。

---

## J2 · Spring Boot 业务 API

> `TODO(JAVA-KNOWLEDGE-J2)`：J1 通过后扩展 Spring Boot、JPA、事务、Flyway、Security 和测试卡片。

### 目标

复刻 Python 求职项目中的**非 AI 基础能力**，理解 Spring Boot 分层、依赖注入、JPA 持久化、事务、迁移和安全边界。

### 学习内容

- Spring Boot 项目结构、启动流程、Profile、配置和依赖注入。
- Controller、Service、Repository、DTO、Entity 和领域对象的职责边界。
- REST 路由、HTTP 方法、状态码、参数校验、全局异常处理和 OpenAPI 文档。
- Spring Data JPA、Entity 关系、查询方法、分页排序、懒加载和 N+1。
- `@Transactional` 边界、回滚、唯一约束和外键失败处理。
- Flyway 或 Liquibase 任选一个管理迁移；不并行学习两套。
- Spring Security、密码存储、JWT 或 Session 的最小实现、当前用户上下文和组织数据隔离。
- MockMvc、切片测试和集成测试分层。

### 项目任务

- 实现精简版 IT 服务台 API：组织、用户、工单、评论、设备和软件权限。
- 只复刻认证、用户隔离、基础角色、工单 CRUD 和审计字段，不实现 RAG、模型调用或工作流。
- 用迁移脚本管理表结构；打印一条 JPA SQL 并与 SQLAlchemy/手写 SQL 对照。
- 故意制造唯一约束或外键失败，观察事务回滚后服务如何继续使用。
- 在测试数据中复现一次 N+1，并用 JOIN FETCH 或批量加载修复。
- 编写认证、越权、非法状态和事务失败测试。
- 与 FastAPI + SQLAlchemy 版本对照解释分层、依赖注入、校验、迁移和测试差异。

### 前进条件

- 本地 Compose 可启动应用和 PostgreSQL，迁移与测试可重复执行。
- 能画出一个请求从 Controller 到 Service、Repository 再返回的路径。
- 能解释 Entity、Repository、事务和数据库约束各自保护什么。
- 能对照解释 Spring Data JPA 与 SQLAlchemy 的相似点和差异。
- 能说明 Spring Security 与 FastAPI 认证依赖在当前用户、权限和数据隔离上的差异。

---

## J3 · Java + Python AI 服务对照

> `TODO(JAVA-KNOWLEDGE-J3)`：J2 通过且 Python 求职服务仍可运行后，扩展跨服务调用、身份传递、trace、超时和降级卡片。
> `TODO(SPRING-AI-CONCEPT)`：J3 只做 Spring AI 概念对照，不做第二 AI 作品。

### 目标

理解企业中常见的“Java 承载业务系统，Python 承载 AI 服务”的协作边界，但只做轻量集成和概念对照，不制作第二个完整 AI 项目。

### 学习内容

- Java 业务系统与 Python AI 服务的职责划分：用户、权限、审计、工单在 Java；RAG 和模型编排在 Python。
- OpenAPI 契约、RestClient 或 OpenFeign 调用、超时、重试、降级和错误映射。
- 用户上下文、权限范围、请求 ID 和链路日志传递。
- 为什么 Python 服务不能接受“绕过权限查全库”的请求。
- 选读 Spring AI ChatClient、Tool Calling 和 RAG 文档，仅对照概念，不实现第二作品。

### 项目任务

- 让 J2 的一个接口调用仍在运行的 Python 求职项目 AI 服务，或调用一个按其 OpenAPI 契约实现的本地 mock。
- 传递用户 ID、组织范围和请求 ID；不传递管理员全量凭据。
- 演示 Python 服务超时、错误和不可用时的 Java 降级路径。
- 用同一个请求 ID 串联 Java 与 Python 日志。
- 写一份对照说明：Spring AI、LangChain/LangGraph 与 Python 原生 SDK 在 ChatClient、工具、结构化输出和 RAG 中的概念对应。

### 前进条件

- 能解释哪些能力留在 Java、哪些能力留给 Python、为什么权限和审计必须在业务系统侧闭环。
- 能定位一次跨服务请求日志链路。
- 超时和失败不会导致 Java API 无明确响应。
- 能向面试官解释 Spring AI 与 Python 求职项目的概念迁移，不声称已有完整 Spring AI 作品。

---

## 三、后置与暂缓项

以下内容不进入当前 Java 路线；只有未来目标明确转向 Java 主就业岗，再重新拆分路线：

- Spring AI 完整 RAG、工具调用和工作流实现。
- Spring Cloud、微服务、消息队列、Redis、分布式事务。
- Kubernetes、服务网格、多环境部署和高可用。
- JVM 深度调优、反射、注解处理器、设计模式全集和 GUI。
- OAuth2 授权服务器、SAML 和复杂组织权限平台。

若未来决定把 Java 升级为主就业栈，必须同步更新[学习路线](学习路线.md)、[学习背景](学习背景.md)和本文，不能只在对话中形成新计划。

## 四、主资料索引

- [Java 官方学习入口](https://dev.java/learn/)
- [JUnit 5 官方站点](https://junit.org/junit5/)
- [Spring Boot Reference](https://docs.spring.io/spring-boot/index.html)
- [Spring Boot System Requirements](https://docs.spring.io/spring-boot/system-requirements.html)
- [Spring Data JPA Reference](https://docs.spring.io/spring-data/jpa/reference/)
- [Spring Security Reference](https://docs.spring.io/spring-security/reference/)
- [Spring AI Reference](https://docs.spring.io/spring-ai/reference/)：仅 J3 概念对照。
