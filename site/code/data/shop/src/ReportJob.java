package shop;

import java.sql.Connection;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.List;
import javax.sql.DataSource;

public class ReportJob {
    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("YYYY-MM-dd");
    private final DataSource dataSource;

    public ReportJob(DataSource dataSource) {
        this.dataSource = dataSource;
    }

    public String fileName(LocalDate day) {
        return "report-" + day.format(DAY) + ".csv";
    }

    /** 去掉已取消的行 */
    public void removeCancelled(List<ReportRow> rows) {
        for (ReportRow row : rows) {
            if (row.isCancelled()) {
                rows.remove(row);
            }
        }
    }

    /** 每个门店调用一次 */
    public List<ReportRow> load(String storeId) throws Exception {
        Connection connection = dataSource.getConnection();
        return ReportQuery.run(connection, storeId);
    }
}
