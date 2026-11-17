# 校园选课

最近更新：2026-11-17

表：`students`。一行是一名学生。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `student_no` | 学号，必须填写且唯一 |
| `name` | 姓名，必须填写，允许同名 |
| `email` | 可以是 NULL；填了的话必须唯一 |

表：`courses`。一行是一门课，不是某学期的一次开课。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `code` | 课程代码，必须填写且唯一 |
| `title` | 课程名，必须填写，允许同名 |
| `credits` | 学分，必须是 1 到 6 的整数 |

表：`enrollments`。一行是某学生在某学期选某门课。不要把姓名或课程名复制进来。

| 字段 | 含义 |
|---|---|
| `student_id` | 学生编号，必须填写，引用 `students.id` |
| `course_id` | 课程编号，必须填写，引用 `courses.id` |
| `term` | 学期，必须填写，只允许 `2026-spring` 或 `2026-fall` |
| `status` | `enrolled` 在修，`completed` 已修完；省略时为 `enrolled` |

`student_id`、`course_id`、`term` 共同作为主键。只改状态不能在同学期再写一条。

## 题目

### 1. 解释关系并自行建表〔L2〕

在 `design.md` 说明三张表各自一行代表什么，以及为什么学生和课程是多对多。为什么姓名不能唯一？为什么学期不能只是备注？然后在 `schema.sql` 按上表创建三张表，导入 `seed.sql`，确认同名学生、没选课的学生和没人选的课都保留。

### 2. 验证关键约束〔L2〕

先运行下列 11 个 AI 固定关键探针。探针里的写入和回滚只是验证脚手架，不是本周作答语法；每个文件都会自行回滚。`probes/` 中未列出的文件保留为可选补查，不是必做步骤。

| 文件 | 结果 | 原因 |
|---|---|---|
| `probes/01-duplicate-student-id.sql` | 拒绝 | 学生编号不能重复 |
| `probes/02-duplicate-student-no.sql` | 拒绝 | 学号不能重复 |
| `probes/05-same-student-name.sql` | 成功 | 不同编号允许同名 |
| `probes/07-another-null-email.sql` | 成功 | 已有空邮箱时仍允许省略邮箱 |
| `probes/14-credits-below-minimum.sql` | 拒绝 | 零学分不在允许范围内 |
| `probes/15-credits-above-maximum.sql` | 拒绝 | 七学分不在允许范围内 |
| `probes/19-duplicate-enrollment.sql` | 拒绝 | 同学期同学生同课程不能重复，即使状态不同 |
| `probes/20-another-term.sql` | 成功 | 相同学生与课程可以在另一个学期再次出现 |
| `probes/21-missing-student.sql` | 拒绝 | 选课不能引用不存在的学生 |
| `probes/22-missing-course.sql` | 拒绝 | 选课不能引用不存在的课程 |
| `probes/27-unknown-status.sql` | 拒绝 | 选课状态只允许两个规定值 |

### 3. 组合主键与 NULL〔L2〕

先运行 `probes/23-null-enrollment-student.sql`、`probes/24-null-enrollment-course.sql`、`probes/25-null-enrollment-term.sql`，观察组合主键中的 NULL 是否被拒绝。SQLite 的非整数单列主键和复合主键列仍可能接受 NULL；如果某条探针被接受，回到 `schema.sql` 给对应列补 `NOT NULL`，在空库重建并重新导入 `seed.sql`，再重跑第 2 题的关键探针。

在 `answers.md` 对照探针说明：学生编号、学号、课程代码和报名组合主键分别防止什么？外键阻止的是哪两类错误？

### 4. 外键开关实验〔L2〕

先运行 `probes/21-missing-student.sql` 复习外键拒绝，再运行 `probes/30-fk-off-missing-student.sql`，观察同一条插入的结果和 SELECT 输出。在 `answers.md` 回答：为什么同一条插入两次结果不同？为什么本周每个新连接都要求先启用外键？在关闭外键时写进去的坏行，重新启用后会自动消失吗？

### 5. 直接存名字的代价〔L3〕

假设当初没有 `students` 和 `courses` 表，`enrollments` 直接存学生姓名和课程名，也能记录“谁在哪学期选了什么课”。在 `answers.md` 回答：林青改名为林小青后要改哪些地方，漏改一行会出现什么矛盾？如果某行把姓名错写成“林清”，这张表里有任何约束能发现吗？对照第 1 题的三表设计，说明存编号而不是存名字解决了什么。

### 6. 增加授课安排〔L3〕

学校要记录授课安排：一名教师可以教多门课，一门课只有一名负责教师。

表：`instructors`

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `name` | 必须填写，允许同名 |
| `office` | 可以 NULL；填了就不能与别人重复 |

在 `6.sql` 先创建 `instructors` 表，再用本周的 `ALTER TABLE` 添加列操作给 `courses` 加可空的 `instructor_id`，让它引用教师编号——先想清楚外键应该加在哪一侧。SQLite 启用外键且表中已有数据时，用 [`ADD COLUMN`](https://www.sqlite.org/lang_altertable.html#alter_table_add_column) 添加含 `REFERENCES` 的列，默认值必须是 `NULL`；可以省略 `DEFAULT`。这一操作不必重建 `courses`。

完成后运行 `probes/31-duplicate-office.sql`、`probes/32-missing-instructor.sql`、`probes/33-assign-instructor.sql` 核对，并查询确认原有 5 门课程的 `instructor_id` 都是 NULL。

### 7. 记录每次上课签到〔L4〕

出勤系统要记录每一次签到，而不是只记录“某学生选过某课”。同一名学生在同一门课、同一学期可以签到多次。

表：`attendance`。一行是一次签到事件。

| 字段 | 含义 |
|---|---|
| `id` | 整数主键 |
| `student_id` | 学生编号，必须填写，引用 `students.id` |
| `course_id` | 课程编号，必须填写，引用 `courses.id` |
| `term` | 学期，必须填写，只允许 `2026-spring` 或 `2026-fall` |
| `checked_in_at` | 签到时间，必须填写 |

在 `7.sql` 创建 `attendance`，然后用 `probes/34-attendance-repeat.sql` 到 `probes/39-attendance-missing-course.sql` 核对：同一学生、课程、学期可以留下多条签到；缺失或为 NULL 的学生、课程被拒绝；未知学期被拒绝；重复签到编号被拒绝。

在 `answers.md` 说明：为什么 `(student_id, course_id, term)` 不能作为这张表的主键？`attendance` 与 `enrollments` 分别记录什么不同的事实？

### 8. 保留数据增加退课日期〔L3〕

在 `8.sql` 中用本周的 `ALTER TABLE` 添加列操作，不重建 `enrollments`，也不修改任何已有报名行，给这张表增加可空的退课日期 `dropped_on`。用两条查询分别确认：总行数不变；逐行列出组合身份和新列，新列全部为空。不要把任何一行的退课日期写成具体日期。然后在 `answers.md` 对照第 3、7 题说明：加了 `dropped_on` 之后组合主键变不变？为什么这一列必须可空？
