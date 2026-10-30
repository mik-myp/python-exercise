# Java AI 应用开发学习知识全景

最近更新：2026-10-30。本文对应[Java AI 应用开发学习路线](Java学习路线.md)。

> 2026-10-30 起：Java 定位**待定**（见 `TODO(JAVA-DECISION)`），Python 主线先行；本文旧正文（基于 IT 服务台业务域与"后置对照层"假设）已随旧路线作废。Java 定位在 Python M7 完成前后决定后，本文再按当时定位重写，历史版本由 Git 追溯。

## 一、定位与使用规则

### 1. 与 Python 主线的关系

本文复用企业 IT 服务台业务域，不重新发明第二业务案例：

- 组织 Organization
- 用户 User
- 工单 Ticket
- 评论 Comment
- 设备 Device
- 软件 Software
- 权限申请 Access Request
- 文档 Document
- 审批 Approval
- 审计 Audit

Java 侧重点是把同一业务用现代 Java、Spring Boot、Spring Data JPA、Spring Security 和跨服务调用理解一遍。

### 2. 当前粒度

J1～J3 是中粒度知识全景：

- 每个里程碑有知识域和概念卡片。
- 不展开所有 Java/Spring API。
- 不包含 Spring AI 第二作品。
- Java 启动前再核对当前 Spring Boot、Spring Security 和 Spring Data 版本。

### 3. 后续扩展 TODO

- `TODO(JAVA-KNOWLEDGE-J1)`：Python M13 通过后，把 J1 从中粒度扩展为超细卡片。
- `TODO(JAVA-KNOWLEDGE-J2)`：J1 通过后，把 J2 扩展为 Spring Boot / JPA / Security / Testing 完整卡片。
- `TODO(JAVA-KNOWLEDGE-J3)`：J2 通过后，把 J3 扩展为跨服务调用完整卡片。
- `TODO(SPRING-VERSION-SNAPSHOT)`：Java 启动前核对当前 Spring Boot、Spring Data、Spring Security 和 Java 版本。
- `TODO(SPRING-AI-CONCEPT)`：J3 只做 Spring AI 概念对照，不做第二 AI 作品。

### 4. 全局依赖图

```mermaid
flowchart TD
    A[现代 Java] --> B[构建与测试]
    B --> C[Spring Boot REST]
    C --> D[Spring Data JPA]
    D --> E[事务与关系]
    C --> F[Spring Security]
    F --> G[组织隔离]
    E --> H[工单/设备/申请]
    H --> I[跨服务调用]
    I --> J[Python AI 服务]
    J --> K[权限与审计边界]
```

---

# J1 · Java 语言最小集知识全景

## J1 总览

J1 的目标是用已有 Python 基础迁移到现代 Java，理解类型化代码、集合、Stream、异常和构建测试。

```mermaid
flowchart TD
    A[类型系统] --> B[类/接口/record]
    B --> C[集合]
    C --> D[Stream]
    D --> E[Optional]
    B --> F[异常]
    F --> G[JUnit]
    A --> H[Maven/Gradle]
```

---

## J1-A · 类型与对象模型

### J1-K01 · 静态类型 Static Typing

- **定义**：变量、参数和返回值类型在编译期声明和检查。
- **项目用途**：Java API、DTO、JPA Entity 都依赖显式类型。
- **最小理解**：知道编译期类型检查不等于业务数据合法。
- **暂缓范围**：复杂泛型型变。
- **常见误用**：把所有对象都声明为 Object 或 Map。
- **相关概念**：类、接口、record、DTO。
- **排错路径**：类型错误 → 先看方法契约，再改数据结构。
- **顺序角色**：入口。

### J1-K02 · Class

- **定义**：描述对象状态和行为的类型。
- **项目用途**：服务、实体、配置和工具类的基础。
- **最小理解**：字段、构造器、方法、访问控制。
- **暂缓范围**：复杂继承层次。
- **常见误用**：所有字段 public + getter/setter，没有业务边界。
- **相关概念**：对象、封装、服务。
- **顺序角色**：入口。

### J1-K03 · Interface

- **定义**：定义一组行为契约，类实现接口。
- **项目用途**：隔离服务依赖、测试替身和业务边界。
- **最小理解**：面向接口编程便于替换实现。
- **暂缓范围**：默认方法复杂设计。
- **常见误用**：每个类都先抽接口，但没有多实现必要。
- **相关概念**：多态、依赖注入。
- **顺序角色**：核心。

### J1-K04 · Record

- **定义**：不可变数据载体的简写类。
- **项目用途**：DTO、命令结果、汇总结果。
- **最小理解**：record 自动生成构造器、访问器、equals/hashCode/toString。
- **暂缓范围**：紧凑构造器高级用法。
- **常见误用**：把可变业务实体写成 record。
- **相关概念**：DTO、不可变数据。
- **顺序角色**：核心。

### J1-K05 · Package

- **定义**：Java 类的命名空间和模块组织方式。
- **项目用途**：按 controller、service、repository、domain 组织项目。
- **最小理解**：包名影响访问权限和项目结构。
- **暂缓范围**：JPMS 模块系统。
- **常见误用**：所有类放在一个包，职责混乱。
- **相关概念**：访问控制、项目结构。
- **顺序角色**：核心。

### J1-K06 · Inheritance / Composition

- **定义**：继承复用父类结构，组合通过持有对象复用行为。
- **项目用途**：服务设计更倾向组合。
- **最小理解**：不要为了复代码而滥用继承。
- **暂缓范围**：设计模式全集。
- **常见误用**：深层继承导致修改困难。
- **顺序角色**：核心。

### J1-K07 · Enum

- **定义**：有限命名常量类型。
- **项目用途**：工单状态、申请状态、角色。
- **最小理解**：enum 可带字段和方法。
- **暂缓范围**：复杂 enum 状态机。
- **相关概念**：状态、switch、校验。
- **顺序角色**：核心。

**J1-A 自查**

1. Java 静态类型解决了什么、不解决什么？
2. record 和普通类有什么差异？
3. 什么时候用接口？
4. 为什么业务实体不适合随便用 record？
5. enum 适合哪些字段？
6. 组合和继承如何选择？

---

## J1-B · 集合与函数式处理

### J1-K08 · Collections Framework

- **定义**：Java 标准库中的 List、Set、Map、Queue 等容器体系。
- **项目用途**：内存过滤、汇总、组织数据和测试数据。
- **最小理解**：知道常用实现和不可变集合工厂。
- **暂缓范围**：并发集合。
- **常见误用**：把 ArrayList 当万能结构。
- **相关概念**：泛型、Stream。
- **顺序角色**：核心。

### J1-K09 · Generics

- **定义**：让类和方法参数化类型。
- **项目用途**：Repository、DTO、泛型工具。
- **最小理解**：能读懂 `List<T>`、`Map<K,V>`、返回泛型。
- **暂缓范围**：复杂型变。
- **常见误用**：用原始类型绕过泛型。
- **相关概念**：集合、类型安全。
- **顺序角色**：核心。

### J1-K10 · Stream API

- **定义**：以声明式管道处理集合数据。
- **项目用途**：组织过滤、状态统计、权限检查。
- **最小理解**：map/filter/reduce/collect 与 Python 推导式对照。
- **暂缓范围**：并行流。
- **常见误用**：在 Stream 中做副作用和复杂事务。
- **相关概念**：Optional、集合、lambda。
- **顺序角色**：核心。

### J1-K11 · Optional

- **定义**：显式表示可能没有返回值。
- **项目用途**：查找用户、查找工单、可能缺失的配置。
- **最小理解**：用于返回值，避免 null 传播；不是到处替代 if。
- **暂缓范围**：Optional 序列化争议。
- **常见误用**：`Optional.get()` 不检查；字段滥用 Optional。
- **相关概念**：空集合、异常、查找服务。
- **排错路径**：NoSuchElementException → 检查 empty 分支。
- **顺序角色**：核心。

### J1-K12 · Immutability

- **定义**：对象创建后状态不改变。
- **项目用途**：DTO、命令、值对象应尽量稳定。
- **最小理解**：record、不可变集合和防御性复制。
- **暂缓范围**：并发内存模型。
- **常见误用**：把外部可变集合直接暴露。
- **顺序角色**：核心。

**J1-B 自查**

1. List、Set、Map 的核心差异是什么？
2. Stream 的 map/filter/reduce 分别对应什么？
3. Optional 的正确用途是什么？
4. 什么时候返回空集合而不是 null？
5. 如何避免集合被外部修改？

---

## J1-C · 异常、时间与 JSON

### J1-K13 · Exception Hierarchy

- **定义**：Java 用 checked/unchecked exception 表达不同错误模型。
- **项目用途**：文件读取失败、非法数据、业务规则冲突。
- **最小理解**：知道何时抛运行时异常、何时捕获、何时向上传播。
- **暂缓范围**：异常性能优化。
- **常见误用**：捕获后吞错。
- **相关概念**：日志、测试、全局异常处理。
- **顺序角色**：核心。

### J1-K14 · Try-with-resources

- **定义**：自动关闭实现 AutoCloseable 的资源。
- **项目用途**：文件和 JSON 流读取。
- **最小理解**：资源必须关闭。
- **常见误用**：手动 close 忘记 finally。
- **顺序角色**：核心。

### J1-K15 · Date / Time API

- **定义**：`java.time` 提供日期、时间、时区和时长类型。
- **项目用途**：工单创建时间、处理时长、过期时间。
- **最小理解**：区分 LocalDate、LocalDateTime、Instant、Duration。
- **暂缓范围**：旧 Date/Calendar。
- **常见误用**：用字符串比较时间。
- **顺序角色**：核心。

### J1-K16 · JSON Serialization

- **定义**：Java 对象与 JSON 的转换。
- **项目用途**：命令行数据输入输出和 REST DTO。
- **最小理解**：字段命名、null、枚举、嵌套对象和数组。
- **暂缓范围**：自定义序列化器。
- **相关概念**：DTO、record、API。
- **顺序角色**：核心。

**J1-C 自查**

1. Checked 和 unchecked exception 的差异是什么？
2. 什么资源必须关闭？
3. Instant 和 LocalDateTime 有什么差异？
4. 枚举序列化要注意什么？
5. 为什么 JSON DTO 要稳定？

---

## J1-D · 构建与测试

### J1-K17 · Maven / Gradle

- **定义**：Java 项目的构建、依赖管理和生命周期工具。
- **项目用途**：编译、测试、打包 Spring 应用。
- **最小理解**：任选一个，理解依赖、源码目录、测试目录和打包产物。
- **暂缓范围**：自定义复杂插件。
- **常见误用**：同时学习两套构建工具。
- **顺序角色**：核心。

### J1-K18 · JUnit 5

- **定义**：Java 主流单元测试框架。
- **项目用途**：验证命令行工具和后续 Spring 服务。
- **最小理解**：`@Test`、断言、参数化测试、异常测试。
- **暂缓范围**：测试引擎扩展。
- **常见误用**：只测 happy path。
- **顺序角色**：核心。

### J1-K19 · 命令行数据工具

- **定义**：J1 项目成果，用 Java 读取 IT 服务台 JSON 并统计。
- **项目用途**：把语言概念映射到 Python 求职项目业务域。
- **最小理解**：组织过滤、状态统计、越权引用、输出报告。
- **顺序角色**：核心。

**J1-D 自查**

1. Maven/Gradle 分别管理什么？
2. JUnit 参数化测试解决什么？
3. 命令行工具至少覆盖哪些业务规则？
4. Java 构建产物是什么？
5. Python 和 Java 测试组织有什么相似点？

---

# J2 · Spring Boot 业务 API 知识全景

## J2 总览

J2 复刻企业 IT 服务台的非 AI 基础能力，理解 Spring Boot、JPA、Security 和测试。

```mermaid
flowchart TD
    A[Spring Boot] --> B[REST Controller]
    B --> C[Service]
    C --> D[Spring Data JPA]
    D --> E[Flyway Migration]
    D --> F[Transaction]
    B --> G[DTO / Validation]
    B --> H[Spring Security]
    H --> I[Current User / Org]
    I --> J[Authorization Tests]
```

---

## J2-A · Spring Boot 基础

### J2-K01 · Spring Boot Application

- **定义**：Spring Boot 提供自动配置和独立运行的 Java 应用入口。
- **项目用途**：IT 服务台 Java API 的运行基础。
- **最小理解**：启动类、依赖、starter、配置文件。
- **暂缓范围**：Spring Boot 启动源码。
- **常见误用**：把所有逻辑写进启动类。
- **顺序角色**：入口。

### J2-K02 · Auto Configuration

- **定义**：Spring Boot 根据类路径和配置自动装配常见 Bean。
- **项目用途**：Web、JPA、Security、Actuator 配置基础。
- **最小理解**：自动配置方便但边界需要理解。
- **暂缓范围**：自定义 starter。
- **常见误用**：不理解 Bean 来源，盲目覆盖配置。
- **顺序角色**：核心。

### J2-K03 · Dependency Injection

- **定义**：容器创建和注入对象依赖。
- **项目用途**：Controller 注入 Service，Service 注入 Repository。
- **最小理解**：构造器注入优先，便于测试。
- **暂缓范围**：复杂 Bean 生命周期。
- **常见误用**：字段注入导致测试困难。
- **顺序角色**：核心。

### J2-K04 · Configuration / Profile

- **定义**：外部化应用配置并按环境切换。
- **项目用途**：数据库、安全、日志、外部服务。
- **最小理解**：环境变量优先，密钥不入源码。
- **暂缓范围**：多云配置中心。
- **顺序角色**：核心。

### J2-K05 · Actuator

- **定义**：提供健康检查、指标和管理端点的模块。
- **项目用途**：生产健康检查与观测。
- **最小理解**：只暴露必要端点。
- **暂缓范围**：完整监控体系。
- **顺序角色**：后置。

**J2-A 自查**

1. Spring Boot 自动配置解决什么？
2. 为什么构造器注入更适合测试？
3. 配置来自哪里？
4. Actuator 为什么要限制暴露？
5. 启动类和业务类职责如何区分？

---

## J2-B · REST API 与校验

### J2-K06 · Controller

- **定义**：处理 HTTP 请求和响应的 Web 层。
- **项目用途**：工单、用户、设备、软件 API。
- **最小理解**：路由、方法、状态码、DTO 转换，不写业务规则。
- **常见误用**：Controller 直接操作数据库。
- **顺序角色**：核心。

### J2-K07 · Service

- **定义**：承载业务规则和用例编排的层。
- **项目用途**：创建工单、检查状态、组织隔离、审批规则。
- **最小理解**：Service 方法对应一个用例，而不是纯 getter/setter 转发。
- **常见误用**：贫血服务。
- **顺序角色**：核心。

### J2-K08 · DTO

- **定义**：接口输入输出对象。
- **项目用途**：创建工单请求、工单响应、错误响应。
- **最小理解**：DTO 与 JPA Entity 分离。
- **常见误用**：直接返回 Entity。
- **顺序角色**：核心。

### J2-K09 · Validation

- **定义**：对请求字段进行非空、长度、枚举、范围校验。
- **项目用途**：工单标题、描述、状态。
- **最小理解**：校验失败要有统一错误响应。
- **暂缓范围**：自定义校验器全集。
- **顺序角色**：核心。

### J2-K10 · Error Handling

- **定义**：全局异常处理器把异常转为 API 错误。
- **项目用途**：认证、授权、校验、冲突、资源不存在。
- **最小理解**：与 Python API 错误结构对齐。
- **顺序角色**：核心。

**J2-B 自查**

1. Controller 不应该做什么？
2. Service 方法如何对应用例？
3. 为什么不直接返回 Entity？
4. 校验失败返回什么结构？
5. 403 和 404 的策略是否与 Python 项目一致？

---

## J2-C · Spring Data JPA 与数据库

### J2-K11 · Entity

- **定义**：映射数据库表的 JPA 对象。
- **项目用途**：Organization、User、Ticket、Device 等实体。
- **最小理解**：主键、列、可空、枚举、时间戳。
- **暂缓范围**：复杂继承映射。
- **顺序角色**：核心。

### J2-K12 · Repository

- **定义**：Spring Data 提供的数据访问接口。
- **项目用途**：按方法名或自定义 JPQL 查询。
- **最小理解**：方法名查询不是魔法，最终仍是 SQL。
- **常见误用**： repository 方法绕过组织过滤。
- **顺序角色**：核心。

### J2-K13 · Persistence Context

- **定义**：JPA 管理实体状态的工作区。
- **项目用途**：与 SQLAlchemy Session 对照。
- **最小理解**：dirty checking、flush、commit 的基本语义。
- **暂缓范围**：二级缓存。
- **顺序角色**：核心。

### J2-K14 · Relationship Mapping

- **定义**：JPA 映射一对多、多对多等对象关系。
- **项目用途**：组织→用户、工单→评论、用户→角色。
- **最小理解**：外键仍在数据库，relationship 只是对象导航。
- **常见误用**：滥用双向关系导致加载混乱。
- **顺序角色**：核心。

### J2-K15 · Transaction

- **定义**：`@Transactional` 定义方法级事务边界。
- **项目用途**：创建工单、状态迁移、审批执行。
- **最小理解**：事务在服务层用例边界，不能随意加在 Controller。
- **暂缓范围**：全部传播级别。
- **顺序角色**：核心。

### J2-K16 · N+1 Query

- **定义**：访问集合关系时触发额外查询。
- **项目用途**：工单列表查用户/设备时常见。
- **最小理解**：识别 SQL 数量，用 JOIN FETCH 或批量加载。
- **顺序角色**：核心。

### J2-K17 · Flyway

- **定义**：用版本化 SQL 管理 Java 项目数据库结构。
- **项目用途**：与 Python Alembic 对照。
- **最小理解**：迁移文件命名、顺序、不可随意修改历史。
- **顺序角色**：核心。

**J2-C 自查**

1. JPA Entity 和 DTO 为什么分离？
2. Repository 方法名如何生成 SQL？
3. Persistence Context 与 SQLAlchemy Session 有什么相似点？
4. `@Transactional` 放哪里更合理？
5. N+1 如何识别和修复？
6. Flyway 历史迁移为什么不能随便改？

---

## J2-D · Spring Security 与组织隔离

### J2-K18 · Filter Chain

- **定义**：请求进入 Controller 前经过的安全过滤器链。
- **项目用途**：认证、授权、CORS、安全头。
- **最小理解**：先理解链路，再写配置。
- **暂缓范围**：自定义复杂过滤器。
- **顺序角色**：核心。

### J2-K19 · Authentication / Authorization

- **定义**：识别用户身份与判断访问权限。
- **项目用途**：当前用户、组织、角色、资源所有权。
- **最小理解**：认证成功不代表能访问他组织数据。
- **顺序角色**：核心。

### J2-K20 · Password Storage

- **定义**：用适配器哈希和验证密码。
- **项目用途**：注册/登录。
- **最小理解**：不存明文；算法与 Python 项目可不同但安全原则相同。
- **顺序角色**：核心。

### J2-K21 · Current User Context

- **定义**：从 SecurityContext 获取当前认证用户并传入服务。
- **项目用途**：所有资源查询必须带当前用户和组织。
- **常见误用**：信任请求参数中的 userId。
- **顺序角色**：核心。

### J2-K22 · Method Security

- **定义**：在服务方法上声明角色或权限。
- **项目用途**：管理员管理用户、普通用户创建工单。
- **最小理解**：方法权限不能替代数据所有权过滤。
- **顺序角色**：核心。

**J2-D 自查**

1. Spring Security 请求链路是什么？
2. 认证和授权如何区分？
3. 当前用户从哪里来？
4. 为什么不能信任客户端 userId？
5. 方法权限和数据过滤分别解决什么？

---

## J2-E · 测试

### J2-K23 · MockMvc / WebMvcTest

- **定义**：切片测试 Web 层请求映射和校验。
- **项目用途**：Controller 契约测试。
- **顺序角色**：核心。

### J2-K24 · DataJpaTest / Testcontainers

- **定义**：Repository/JPA 测试，可用真实 PostgreSQL 容器。
- **项目用途**：验证 SQL、约束、事务和关系。
- **顺序角色**：核心。

### J2-K25 · Spring Security Test

- **定义**：模拟认证用户和角色测试权限。
- **项目用途**：未登录、无权限、跨组织访问。
- **顺序角色**：核心。

**J2-E 自查**

1. Web 切片测试不加载什么？
2. JPA 测试为什么用真实数据库更好？
3. 如何模拟不同组织用户？
4. 权限测试至少覆盖哪些路径？
5. 与 FastAPI dependency override 有什么对照？

---

# J3 · Java + Python AI 服务对照知识全景

## J3 总览

J3 不做第二个 AI 作品，而是让 Java 业务系统安全地调用 Python AI 服务。

```mermaid
flowchart LR
    A[Java Spring Boot] --> B[RestClient]
    B --> C[OpenAPI Contract]
    C --> D[Python FastAPI]
    D --> E[RAG / Model]
    A --> F[User / Org Context]
    F --> G[Permission Scope]
    G --> D
    A --> H[Timeout / Retry / Fallback]
    A --> I[Trace ID]
```

### J3-K01 · Service Boundary

- **定义**：Java 与 Python 各自负责的系统边界。
- **项目用途**：Java 保留用户、权限、审计、工单；Python 提供 AI/RAG 能力。
- **最小理解**：拆服务不是为了架构好看，而是职责和迭代差异。
- **顺序角色**：入口。

### J3-K02 · OpenAPI Contract

- **定义**：两个服务共享的 HTTP 接口契约。
- **项目用途**：Java 客户端与 Python API 对齐。
- **最小理解**：请求、响应、错误、认证、流式格式。
- **顺序角色**：核心。

### J3-K03 · RestClient

- **定义**：Spring 同步 HTTP 客户端。
- **项目用途**：调用 Python AI API。
- **最小理解**：Spring 7 中避免继续采用旧 RestTemplate 写新代码。
- **顺序角色**：核心。

### J3-K04 · Timeout / Retry / Fallback

- **定义**：外部调用的时间、重试和降级策略。
- **项目用途**：Python 服务不可用时 Java API 仍有明确响应。
- **顺序角色**：核心。

### J3-K05 · Identity Propagation

- **定义**：Java 把用户身份和权限范围传给 Python。
- **项目用途**：防止 Python 服务收到“查全库”凭据。
- **最小理解**：传 user id/org scope/request id，不传管理员凭据。
- **顺序角色**：核心。

### J3-K06 · Trace / Request ID

- **定义**：跨 Java、Python、模型和工具的调用链标识。
- **项目用途**：生产排错。
- **顺序角色**：核心。

### J3-K07 · Spring AI Concept Mapping

- **定义**：Spring AI 中 ChatClient、Tool、RAG、Advisor 等概念对照。
- **项目用途**：面试解释 Java 生态如何表达同类能力。
- **最小理解**：只对照，不实现第二作品。
- **顺序角色**：后置。

**J3 自查**

1. 哪些能力留在 Java，哪些留给 Python？
2. OpenAPI 契约包含什么？
3. RestClient 如何配置超时？
4. 为什么不能传管理员凭据？
5. request_id 如何贯穿？
6. Spring AI 与 Python 主线如何概念对照？
