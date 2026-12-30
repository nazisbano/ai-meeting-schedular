"""CreateLeavesTable Migration."""

from masoniteorm.migrations import Migration


class CreateLeavesTable(Migration):
    def up(self):
        """
        Run the migrations.
        """
        with self.schema.create("leaves") as table:
            table.increments("id")
            table.integer("user_id").unsigned()
            table.date("start_date")
            table.date("end_date")
            table.text("reason").nullable()
            table.string("status", 30).default("approved")
            table.timestamps()
            table.foreign("user_id").references("id").on("users")

    def down(self):
        """
        Revert the migrations.
        """
        self.schema.drop("leaves")
