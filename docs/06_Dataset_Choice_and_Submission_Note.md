# Dataset Choice and Submission Note

## Primary project dataset

The Market Basket Analysis uses the fixed-seed synthetic retail dataset generated for this project. A basket contains multiple products, so the project can calculate frequent pairs and association measures such as support, confidence, and lift.

## Supplementary customer-sales dataset

The separately supplied `retail_customer_sales_dataset.csv` is included in `supplementary_private/` for aggregate sales, profit, discount, return, region, and category summaries. It contains real customer information and must remain private.

In the supplied file, each transaction ID has one distinct product. It therefore cannot support product-pair association rules. Do not combine all of a customer's purchases across different transactions and label them one basket; that would not represent a single purchase event.

The source/owner did not provide a separate origin or license statement in the CSV. Confirm the dataset provenance and permission with the provider before any redistribution. The current report and script keep the rows local and write aggregate summaries only.

## Submission statement

The main Market Basket Analysis results use the generated synthetic basket data. The real customer-sales file is a private supplementary dataset and is not used by the public Streamlit deployment.
